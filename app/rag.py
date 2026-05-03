"""
RAG (Retrieval-Augmented Generation) module.

Query flow:
  1. MongoDB Atlas Vector Search  →  semantic similarity results
  2. If collection=None OR vector index not ready  →  keyword mock search
"""

import os
from .embeddings import generate_embedding, EMBEDDING_DIM

# ---------------------------------------------------------------------------
# Mock university data — used in dev/no-DB mode
# ---------------------------------------------------------------------------
MOCK_UNIVERSITIES = [
    {
        "name": "Harvard University",
        "location": "Cambridge, MA, USA",
        "admission_requirements": {
            "gpa": "3.9+",
            "sat": "1500-1580",
            "act": "34-36",
            "notes": "Holistic review; essays, extracurriculars, and recommendations are critical.",
        },
        "fees": "$54,768/year tuition",
        "source_url": "https://college.harvard.edu/admissions",
        "score": 0.99,
    },
    {
        "name": "MIT (Massachusetts Institute of Technology)",
        "location": "Cambridge, MA, USA",
        "admission_requirements": {
            "gpa": "3.9+",
            "sat": "1510-1580",
            "act": "34-36",
            "notes": "Strong emphasis on STEM aptitude, research experience, and problem-solving.",
        },
        "fees": "$57,986/year tuition",
        "source_url": "https://admissions.mit.edu",
        "score": 0.97,
    },
    {
        "name": "Stanford University",
        "location": "Stanford, CA, USA",
        "admission_requirements": {
            "gpa": "3.96+",
            "sat": "1500-1570",
            "act": "34-36",
            "notes": "Seeks intellectual vitality and diversity of perspectives.",
        },
        "fees": "$56,169/year tuition",
        "source_url": "https://admission.stanford.edu",
        "score": 0.96,
    },
    {
        "name": "University of Oxford",
        "location": "Oxford, UK",
        "admission_requirements": {
            "gpa": "Equivalent to A*AA at A-Level",
            "sat": "N/A (UK system)",
            "act": "N/A",
            "notes": "Admissions test (e.g., TSA, MAT) and interview required for most courses.",
        },
        "fees": "£9,250/year (UK); £26,770-£39,010/year (international)",
        "source_url": "https://www.ox.ac.uk/admissions/undergraduate",
        "score": 0.95,
    },
    {
        "name": "University of California, Berkeley",
        "location": "Berkeley, CA, USA",
        "admission_requirements": {
            "gpa": "3.89+ (weighted)",
            "sat": "1310-1530",
            "act": "30-35",
            "notes": "Test-optional; strong emphasis on personal insight questions and achievements.",
        },
        "fees": "$14,312/year (in-state); $44,066/year (out-of-state)",
        "source_url": "https://admissions.berkeley.edu",
        "score": 0.93,
    },
    {
        "name": "UMT (University of Management and Technology)",
        "location": "Lahore, Pakistan",
        "admission_requirements": {
            "gpa": "2.5+ / 60%+ marks",
            "sat": "Optional",
            "act": "N/A",
            "notes": "Entry test conducted by UMT. Merit-based selection for BS programs. HSSC/A-Levels required.",
        },
        "fees": "PKR 180,000–350,000/semester depending on program",
        "source_url": "https://www.umt.edu.pk/admissions",
        "score": 0.90,
    },
    {
        "name": "LUMS (Lahore University of Management Sciences)",
        "location": "Lahore, Pakistan",
        "admission_requirements": {
            "gpa": "2.5+ or 60%+",
            "sat": "SAT recommended",
            "act": "N/A",
            "notes": "LCAT test required. Need-blind financial aid available.",
        },
        "fees": "PKR 450,000–600,000/semester",
        "source_url": "https://admission.lums.edu.pk",
        "score": 0.89,
    },
]


# ---------------------------------------------------------------------------
# Mock fallback — keyword search over MOCK_UNIVERSITIES
# ---------------------------------------------------------------------------

def _keyword_search(query_text: str, limit: int = 3) -> list:
    """Score each mock university by how many query words appear in its fields."""
    query_words = set(query_text.lower().split())
    scored = []
    for uni in MOCK_UNIVERSITIES:
        haystack = (
            uni["name"].lower()
            + " " + uni["location"].lower()
            + " " + uni.get("admission_requirements", {}).get("notes", "").lower()
        )
        word_hits = sum(1 for w in query_words if w in haystack)
        scored.append((word_hits, uni["score"], uni))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [uni for _, _, uni in scored[:limit]]


def _local_search(query_text: str, limit: int = 3) -> list:
    """Exact/partial name match search against the local scraped JSON store."""
    import json
    store_path = os.path.join(os.path.dirname(__file__), "local_rag_store.json")
    if not os.path.exists(store_path):
        return []
    try:
        with open(store_path, "r", encoding="utf-8") as f:
            unis = json.load(f)
        query_lower = query_text.lower()
        results = [u for u in unis if query_lower in u.get("name", "").lower() or u.get("name", "").lower() in query_lower]
        return results[:limit]
    except Exception:
        return []

APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN")

async def _live_search_enrichment(university_name: str, missing_field: str) -> dict:
    """
    Triggers Apify's Google Search Actor to find specific missing data for a university.
    Extracts the top organic result URL and snippet.
    """
    if not APIFY_API_TOKEN:
        return {}

    try:
        from apify_client import ApifyClient
        apify_client = ApifyClient(APIFY_API_TOKEN)
        
        query = f"{university_name} {missing_field} official website 2024"
        print(f"INFO: [RAG] Enriching '{university_name}' missing '{missing_field}' via Apify …")
        
        run_input = {
            "queries": query,
            "maxPagesPerQuery": 1,
            "resultsPerPage": 3,
            "saveHtml": False,
        }
        
        run = apify_client.actor("apify/google-search-scraper").call(run_input=run_input)
        items = list(apify_client.dataset(run["defaultDatasetId"]).iterate_items())
        
        # ── Parse organicResults dataset ──────────────────────────────────────
        best_snippet = ""
        best_url = ""
        
        for item in items:
            organic_results = item.get("organicResults", [])
            if not organic_results:
                continue
            
            # Take the first (top) result
            top_result = organic_results[0]
            best_url = top_result.get("url", "")
            best_snippet = top_result.get("snippet", "") or top_result.get("title", "")
            break
        
        if best_url:
            print(f"INFO: [RAG] Enrichment successful for '{university_name}': {best_url}")
            return {
                "enriched_text": best_snippet[:300],
                "new_url": best_url
            }
        else:
            print(f"WARNING: [RAG] Apify SUCCEEDED but no organic results found for '{university_name}'.")
            return {
                "enriched_text": "Contact University for Details",
                "new_url": ""
            }

    except Exception as e:
        print(f"ERROR: [RAG] Enrichment failed for '{university_name}': {e}")
    
    return {}


# ---------------------------------------------------------------------------
# Primary — MongoDB Atlas Vector Search
# ---------------------------------------------------------------------------

async def vector_search(query_text: str, collection, limit: int = 3) -> tuple[list, str]:
    """
    1. Try MongoDB Atlas Vector Search.
    2. Fall back to local RAG JSON store.
    3. If results contain missing data, trigger enrichment.
    4. If empty, return ([], "None") so scraping is triggered.
    """
    # ── MOCK / DEV MODE ──────────────────────────────────────────────────────
    if collection is None:
        local_res = _local_search(query_text, limit)
        if local_res:
            print(f"INFO: [RAG] Using local store for '{query_text}'.")
            return local_res, "Local Store (Mock Mode)"
        print("INFO: [RAG] No MongoDB collection — using mock keyword search.")
        return _keyword_search(query_text, limit), "Mock Keyword Search"

    # ── GENERATE QUERY EMBEDDING ─────────────────────────────────────────────
    query_vector = await generate_embedding(query_text)

    pipeline = [
        {
            "$vectorSearch": {
                "index": "vector_index",
                "path": "vector",
                "queryVector": query_vector,
                "numCandidates": 100,
                "limit": limit,
            }
        },
        {
            "$project": {
                "_id": 0,
                "name": 1,
                "location": 1,
                "admission_requirements": 1,
                "fees": 1,
                "source_url": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    try:
        cursor = collection.aggregate(pipeline)
        results = [doc async for doc in cursor]

        # RELEVANCY THRESHOLD
        results = [r for r in results if r.get("score", 0) > 0.65]

        if not results:
            print("INFO: [RAG] Vector search returned 0 results.")
            local_res = _local_search(query_text, limit)
            results = local_res
            source_name = "Local JSON Store" if local_res else "None"
        else:
            source_name = "MongoDB Atlas Vector Search"

        # ── ENRICHMENT CHECK ──────────────────────────────────────────────────
        enriched_any = False
        for i, res in enumerate(results):
            # Fields that trigger enrichment if they contain placeholders
            is_dead_link = res.get("source_url") in ("See source URL", "", None) or "about:blank" in str(res.get("source_url"))
            is_missing_fees = res.get("fees") in ("See source URL", "See source URL for fee details", "", None)
            
            if is_dead_link or is_missing_fees:
                label = "fees" if is_missing_fees else "official admissions"
                enrichment = await _live_search_enrichment(res.get("name"), label)
                
                if enrichment:
                    if enrichment.get("new_url"):
                        results[i]["source_url"] = enrichment["new_url"]
                    
                    if enrichment.get("enriched_text"):
                        # If it's a "Contact University" fallback
                        if enrichment["enriched_text"] == "Contact University for Details":
                            if is_missing_fees:
                                results[i]["fees"] = "Contact University for Details"
                            if is_dead_link and not results[i]["source_url"]:
                                results[i]["source_url"] = "" # Keep it empty to trigger UI fallback
                        else:
                            # Successful enrichment
                            if is_missing_fees:
                                results[i]["fees"] = enrichment["enriched_text"]
                            
                            # Always update notes with enriched context
                            if "admission_requirements" not in results[i]:
                                results[i]["admission_requirements"] = {}
                            current_notes = results[i]["admission_requirements"].get("notes", "")
                            results[i]["admission_requirements"]["notes"] = f"{current_notes} [Live Update]: {enrichment['enriched_text']}"[:1000]
                    
                    enriched_any = True

        if enriched_any:
            source_name += " + Apify Live Search"

        return results, source_name

    except Exception as e:
        print(f"ERROR: [RAG] Vector search failed: {e}")
        local_res = _local_search(query_text, limit)
        return local_res, "Local JSON Store (Fallback)"
