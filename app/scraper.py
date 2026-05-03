"""
Scraper module — dual-mode university data ingestion.

Pipeline per university:
  PRIMARY   → Direct web scraping via httpx + BeautifulSoup (free, no token needed)
  SECONDARY → Apify Google Search Scraper (if APIFY_API_TOKEN is set)

Both produce the same UniversityData-compatible dict which is then:
  3. Embedded via HuggingFace Inference API (or mock fallback)
  4. Upserted into MongoDB universities collection

Background tasks call `scrape_and_store()`.
"""

import os
import re
import asyncio
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from .embeddings import generate_embedding, build_text_for_embedding

load_dotenv()

APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN")

# Thread pool for blocking I/O calls
_executor = ThreadPoolExecutor(max_workers=4)

# ── Headers that mimic a real browser to avoid bot-detection ─────────────────
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _clean_text(raw: str) -> str:
    """Strip excess whitespace / newlines from scraped text."""
    return re.sub(r"\s+", " ", raw).strip()


def _extract_meta(soup: BeautifulSoup, names: list[str]) -> str:
    """Try multiple meta-tag name variants; return first match."""
    for name in names:
        tag = soup.find("meta", attrs={"name": name}) or soup.find(
            "meta", attrs={"property": name}
        )
        if tag and tag.get("content"):
            return tag["content"].strip()
    return ""


def _parse_page(html: str, url: str) -> dict:
    """
    Parse raw HTML into a structured university info dict.
    Heuristically extracts GPA, SAT, fees, and a text summary.
    """
    soup = BeautifulSoup(html, "html.parser")

    # --- Remove navigation / footer noise ---
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    # --- Title ---
    title = soup.title.string.strip() if soup.title else ""
    desc = _extract_meta(soup, ["description", "og:description"])

    # --- Body text (first ~3 000 chars) ---
    body_text = _clean_text(soup.get_text(separator=" "))[:3000]

    # --- Heuristic extraction helpers ---
    def _find_pattern(pattern: str, default: str = "See source URL") -> str:
        m = re.search(pattern, body_text, re.IGNORECASE)
        return m.group(0).strip() if m else default

    gpa  = _find_pattern(r"GPA[:\s]+[\d.]+[\+\-]?")
    sat  = _find_pattern(r"SAT[:\s]*[\d,]+[\–\-–]?[\d,]*")
    fees = _find_pattern(
        r"(?:tuition|fees?)[:\s]+[\$£₹][\s\d,\.]+(?:/year|per year|annually)?",
    )

    notes = desc or body_text[:600]

    return {
        "name":      title or "Unknown University",
        "location":  "See source URL",
        "admission_requirements": {
            "gpa":   gpa,
            "sat":   sat,
            "act":   "See source URL",
            "notes": notes[:800],
        },
        "fees":       fees,
        "source_url": url,
        "raw_text":   body_text,
    }


def _decode_ddg_href(href: str) -> str | None:
    """
    DuckDuckGo wraps result URLs like:
      //duckduckgo.com/l/?uddg=https%3A%2F%2Fcollege.harvard.edu%2F...
    Extract and decode the real URL from the 'uddg' query parameter.
    """
    if not href:
        return None
    if href.startswith("//"):
        href = "https:" + href
    parsed = urllib.parse.urlparse(href)
    qs = urllib.parse.parse_qs(parsed.query)
    if "uddg" in qs:
        return urllib.parse.unquote(qs["uddg"][0])
    # Already a direct URL
    if href.startswith("http"):
        return href
    return None


# ---------------------------------------------------------------------------
# Step 1a — Direct web scraping via DuckDuckGo (PRIMARY, free)
# ---------------------------------------------------------------------------

_ADMISSIONS_PATTERNS = [
    r"admissions?",
    r"/apply",
    r"undergraduate",
    r"enroll",
    r"requirements",
]


def _sync_direct_scrape(university_name: str) -> dict | None:
    """
    1. Query DuckDuckGo HTML for the university's admissions page.
    2. Decode the result URLs from DDG's redirect links.
    3. Sort so admissions-page URLs come first; try each in order.
    4. Returns first successful parse, or None if all fail.
    """
    query = urllib.parse.quote_plus(
        f"{university_name} university admission requirements GPA SAT fees 2024"
    )
    search_url = f"https://html.duckduckgo.com/html/?q={query}"

    try:
        with httpx.Client(headers=_HEADERS, follow_redirects=True, timeout=20) as client:
            print(f"INFO: [Scraper] DuckDuckGo search for '{university_name}' …")
            resp = client.get(search_url)
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")

            # ── Decode DDG redirect links ─────────────────────────────────────
            result_urls: list[str] = []
            seen: set[str] = set()
            for a in soup.find_all("a", href=True):
                real_url = _decode_ddg_href(a["href"])
                if real_url and real_url not in seen:
                    if "duckduckgo.com" not in real_url:
                        result_urls.append(real_url)
                        seen.add(real_url)
                if len(result_urls) >= 10:
                    break

            print(f"INFO: [Scraper] Found {len(result_urls)} result URLs.")

            if not result_urls:
                print(f"WARNING: [Scraper] No result URLs decoded for '{university_name}'.")
                return None

            # ── Sort: admissions URLs first, then rest ────────────────────────
            def _admissions_score(url: str) -> int:
                return sum(
                    1 for p in _ADMISSIONS_PATTERNS if re.search(p, url, re.IGNORECASE)
                )

            result_urls.sort(key=_admissions_score, reverse=True)

            # ── Try each URL; stop at first success ───────────────────────────
            for url in result_urls:
                try:
                    print(f"INFO: [Scraper] Fetching: {url}")
                    page_resp = client.get(url, timeout=15)
                    if page_resp.status_code in (403, 429, 503):
                        print(f"INFO: [Scraper] {page_resp.status_code} on {url}, trying next …")
                        continue
                    page_resp.raise_for_status()

                    data = _parse_page(page_resp.text, url)
                    data["name"] = university_name  # canonical name

                    # Only accept if we got meaningful content
                    if len(data["raw_text"]) < 100:
                        print(f"INFO: [Scraper] Too little content at {url}, trying next …")
                        continue

                    print(
                        f"INFO: [Scraper] Direct scrape OK for '{university_name}' "
                        f"({len(data['raw_text'])} chars, url={url})."
                    )
                    return data

                except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError) as e:
                    print(f"INFO: [Scraper] Skipping {url}: {e}")
                    continue

            print(f"WARNING: [Scraper] All {len(result_urls)} URLs failed for '{university_name}'.")
            return None

    except Exception as e:
        print(f"ERROR: [Scraper] Direct scrape failed for '{university_name}': {e}")
        return None


# ---------------------------------------------------------------------------
# Step 1b — Apify Google Search Scraper (SECONDARY, requires token)
# ---------------------------------------------------------------------------

def _sync_apify_scrape(university_name: str) -> dict | None:
    """
    Falls back to Apify only when APIFY_API_TOKEN is set and direct scrape failed.
    Returns a parsed university dict or None on failure.
    """
    if not APIFY_API_TOKEN:
        print("INFO: [Apify] Token not set — skipping Apify fallback.")
        return None

    try:
        from apify_client import ApifyClient  # lazy import

        apify_client = ApifyClient(APIFY_API_TOKEN)

        run_input = {
            "queries": (
                f"{university_name} university admission requirements GPA SAT fees 2024\n"
                f"{university_name} university undergraduate apply"
            ),
            "maxPagesPerQuery": 1,
            "resultsPerPage": 5,
        }

        print(f"INFO: [Apify] Starting scrape for '{university_name}' …")
        run = apify_client.actor("apify/google-search-scraper").call(run_input=run_input)
        items = list(apify_client.dataset(run["defaultDatasetId"]).iterate_items())

        snippets, source_url = [], ""
        for item in items:
            for result in item.get("organicResults", [])[:5]:
                snippet = result.get("snippet", "").strip()
                if snippet:
                    snippets.append(snippet)
                if not source_url:
                    source_url = result.get("url", "")

        combined = " ".join(snippets)
        print(f"INFO: [Apify] Scraped {len(snippets)} snippets for '{university_name}'.")

        return {
            "name":     university_name,
            "location": "See source URL",
            "admission_requirements": {
                "gpa":   "See source URL",
                "sat":   "See source URL",
                "act":   "See source URL",
                "notes": combined[:1000] if combined else "No details found via Apify.",
            },
            "fees":       "See source URL for fee details",
            "source_url": source_url,
            "raw_text":   combined,
        }

    except Exception as e:
        print(f"ERROR: [Apify] Scrape failed for '{university_name}': {e}")
        return None


# ---------------------------------------------------------------------------
# Step 1 — Combined scrape (direct first, then Apify fallback)
# ---------------------------------------------------------------------------

def _sync_scrape(university_name: str) -> dict | None:
    """Try direct HTTP scraping first; fall back to Apify if it fails."""
    data = _sync_direct_scrape(university_name)
    if data:
        data["scrape_source"] = "direct"
        return data

    print(f"INFO: [Scraper] Direct scrape returned nothing — trying Apify …")
    data = _sync_apify_scrape(university_name)
    if data:
        data["scrape_source"] = "apify"
    return data


async def _validate_link_apify(url: str) -> bool:
    """
    Uses Apify's Broken Link Checker to verify if a URL is healthy (200 OK).
    Returns True if healthy, False otherwise.
    """
    if not APIFY_API_TOKEN or not url or "See source URL" in url:
        return True  # Fallback to True if no token or invalid URL, or keep it to be checked later

    try:
        from apify_client import ApifyClient
        apify_client = ApifyClient(APIFY_API_TOKEN)
        
        # dainty_screw/find-broken-links-of-your-website Actor
        run_input = {
            "initialUrl": url,
            "maxDepth": 0, # Only check the provided URL
            "maxPages": 1
        }
        
        print(f"INFO: [Apify] Validating link: {url} …")
        run = apify_client.actor("dainty_screw/find-broken-links-of-your-website").call(run_input=run_input)
        items = list(apify_client.dataset(run["defaultDatasetId"]).iterate_items())
        
        # If any item is found with a non-200 status, it's broken
        for item in items:
            if item.get("status") and int(item.get("status")) != 200:
                print(f"WARNING: [Apify] Link {url} is broken (Status: {item.get('status')})")
                return False
        
        print(f"INFO: [Apify] Link {url} is healthy.")
        return True
    except Exception as e:
        print(f"ERROR: [Apify] Link validation failed for {url}: {e}")
        return True # Default to True on error to avoid blocking potentially good links


# ---------------------------------------------------------------------------
# Step 2 — Full pipeline: scrape → validate → embed → store
# ---------------------------------------------------------------------------

async def scrape_and_store(university_name: str, collection) -> bool:
    """
    Background-safe coroutine.
    Returns True when data is stored, False on failure.
    """
    # --- 2a. Scrape (off main thread) ---
    loop = asyncio.get_running_loop()
    data = await loop.run_in_executor(_executor, _sync_scrape, university_name)

    if not data:
        print(f"WARNING: No data scraped for '{university_name}'. Skipping store.")
        return False

    # --- 2b. Link Validation ---
    source_url = data.get("source_url")
    if source_url and source_url != "See source URL":
        is_healthy = await _validate_link_apify(source_url)
        if not is_healthy:
            data["source_url"] = "See source URL"
            data["location"] = "See source URL" # Invalidate location too if it was scraped from a broken page
            # Keep the raw_text but mark link as dead
            print(f"INFO: [Scraper] Marked source_url as dead for '{university_name}'.")

    # --- 2c. Embed ---
    text_blob = build_text_for_embedding(data)
    print(f"INFO: [Embed] Generating embedding for '{university_name}' …")
    data["vector"] = await generate_embedding(text_blob)
    print(f"INFO: [Embed] Embedding generated ({len(data['vector'])} dims).")

    # --- 2d. Upsert into MongoDB ---
    if collection is not None:
        try:
            await collection.update_one(
                {"name": {"$regex": f"^{re.escape(university_name)}$", "$options": "i"}},
                {"$set": data},
                upsert=True,
            )
            print(f"INFO: [DB] Upserted '{university_name}' into MongoDB.")
        except Exception as e:
            print(f"ERROR: [DB] Failed to upsert '{university_name}' into MongoDB: {e}")
    else:
        print(
            f"INFO: [DB] Mock mode — '{university_name}' not persisted "
            f"(connect MongoDB to enable persistence)."
        )

    # Save to local JSON as fallback
    try:
        import json
        store_path = os.path.join(os.path.dirname(__file__), "local_rag_store.json")
        store_data = []
        if os.path.exists(store_path):
            with open(store_path, "r", encoding="utf-8") as f:
                store_data = json.load(f)
        
        updated = False
        for i, item in enumerate(store_data):
            if item.get("name", "").lower() == data.get("name", "").lower():
                store_data[i] = data
                updated = True
                break
        if not updated:
            store_data.append(data)
            
        with open(store_path, "w", encoding="utf-8") as f:
            json.dump(store_data, f, indent=2, ensure_ascii=False)
        print(f"INFO: [Local Store] Saved '{university_name}' to local fallback store.")
    except Exception as e:
        print(f"ERROR: [Local Store] Failed to save '{university_name}': {e}")

    return True


# ---------------------------------------------------------------------------
# Legacy shim — kept for backward compat
# ---------------------------------------------------------------------------

async def trigger_uni_scraper(university_name: str):
    """Legacy interface. Use scrape_and_store() for the full pipeline."""
    print(f"INFO: trigger_uni_scraper called for '{university_name}' (legacy shim).")
    return {"status": "triggered", "university": university_name}
