from __future__ import annotations

from functools import lru_cache

from backend.retrieval.store import StoredChunk


@lru_cache(maxsize=2)
def _load_cross_encoder(model_name: str):
    from sentence_transformers import CrossEncoder
    return CrossEncoder(model_name)


def rerank(
    query: str,
    candidates: list[tuple[str, float]],
    store_get_chunk,
    model_name: str,
    top_n: int,
    enabled: bool,
) -> list[tuple[str, float]]:
    """
    candidates: [(chunk_id, score)] from RRF
    Returns top_n [(chunk_id, rerank_score)] sorted descending.
    Falls back to slice if disabled.
    """
    if not enabled or not candidates:
        return candidates[:top_n]

    cross_encoder = _load_cross_encoder(model_name)
    pairs = []
    valid_ids = []
    for chunk_id, _ in candidates:
        chunk: StoredChunk | None = store_get_chunk(chunk_id)
        if chunk:
            pairs.append([query, chunk.text])
            valid_ids.append(chunk_id)

    if not pairs:
        return candidates[:top_n]

    scores = cross_encoder.predict(pairs)
    ranked = sorted(zip(valid_ids, scores.tolist()), key=lambda x: x[1], reverse=True)
    return ranked[:top_n]
