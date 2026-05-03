"""
Embedding generation for RAG pipeline.

Primary:  HuggingFace Inference API (all-MiniLM-L6-v2, 384 dims)
Fallback: Deterministic hash-based mock (same dims, never crashes)

HF API response shapes handled:
  - [[float, ...]]           → sentence embedding, unwrap outer list
  - [[[float,...], ...], ...]→ token-level embeddings, mean-pool to sentence vec
  - [float, ...]             → already flat, use directly
"""

import os
import hashlib
import httpx
from dotenv import load_dotenv

load_dotenv()

HF_TOKEN        = os.getenv("HF_TOKEN")
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
HF_API_URL      = (
    f"https://router.huggingface.co/hf-inference/models/{EMBEDDING_MODEL}/pipeline/feature-extraction"
)
EMBEDDING_DIM = 384


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _mean_pool(token_embeddings: list[list[float]]) -> list[float]:
    """Average a list of token vectors into a single sentence vector."""
    if not token_embeddings:
        return [0.0] * EMBEDDING_DIM
    dim = len(token_embeddings[0])
    avg = [sum(tok[i] for tok in token_embeddings) / len(token_embeddings) for i in range(dim)]
    return avg


def _unwrap(data) -> list[float] | None:
    """
    Normalise every HF response shape into a flat 1-D float list.
    Returns None if the shape is unrecognisable.
    """
    # Shape: [float, ...]   — already flat
    if data and isinstance(data[0], (int, float)):
        return data

    # Shape: [[float, ...]]   — single sentence embedding wrapped in outer list
    if (
        data
        and isinstance(data[0], list)
        and data[0]
        and isinstance(data[0][0], (int, float))
    ):
        vec = data[0]
        if len(vec) == EMBEDDING_DIM:
            return vec
        # might still be a batch of 1 token → treat as token-level with 1 token
        return _mean_pool(data)  # data is list of token vecs

    # Shape: [[[float,...], ...]]  — token-level embeddings for a batch of 1 sentence
    if (
        data
        and isinstance(data[0], list)
        and data[0]
        and isinstance(data[0][0], list)
    ):
        token_vecs = data[0]   # shape: [n_tokens, dim]
        return _mean_pool(token_vecs)

    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def generate_embedding(text: str) -> list[float]:
    """
    Generate a 384-dimensional embedding for the given text.
    Uses the HuggingFace Inference API when HF_TOKEN is set,
    otherwise falls back to a deterministic mock.
    """
    if HF_TOKEN:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    HF_API_URL,
                    headers={"Authorization": f"Bearer {HF_TOKEN}"},
                    json={"inputs": text, "options": {"wait_for_model": True}},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    vec = _unwrap(data)
                    if vec and len(vec) == EMBEDDING_DIM:
                        return vec
                    # Unexpected shape — log and fall through to mock
                    print(
                        f"WARNING: [HF Embed] Unexpected response shape "
                        f"(got {type(data).__name__}, len={len(data) if isinstance(data, list) else 'n/a'}). "
                        f"Using mock fallback."
                    )
                else:
                    print(f"WARNING: [HF Embed] status {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"WARNING: [HF Embed] Request failed: {e}")

    # ── Deterministic mock fallback ───────────────────────────────────────────
    # Creates unique-ish vectors per text so keyword search still works
    h = int(hashlib.md5(text.encode()).hexdigest(), 16)
    return [(h >> i & 0xFF) / 255.0 for i in range(EMBEDDING_DIM)]


def build_text_for_embedding(uni: dict) -> str:
    """Flatten all university fields into a single string for embedding."""
    req   = uni.get("admission_requirements", {})
    parts = [
        uni.get("name", ""),
        uni.get("location", ""),
        f"GPA {req.get('gpa', '')}",
        f"SAT {req.get('sat', '')}",
        req.get("notes", ""),
        f"Fees: {uni.get('fees', '')}",
        uni.get("raw_text", ""),
    ]
    return " ".join(p for p in parts if p.strip())
