from __future__ import annotations

import numpy as np

from backend.retrieval.store import VectorStore


def semantic_search(store: VectorStore, query_vec: np.ndarray, k: int) -> list[tuple[str, float]]:
    """Return [(chunk_id, cosine_score)] sorted descending."""
    return store.search(query_vec, k)
