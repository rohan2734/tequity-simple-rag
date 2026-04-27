from __future__ import annotations

from rank_bm25 import BM25Okapi

from backend.retrieval.store import VectorStore


def keyword_search(store: VectorStore, query: str, k: int) -> list[tuple[str, float]]:
    """Return [(chunk_id, bm25_score)] sorted descending, top-k."""
    corpus_texts, corpus_ids = store.get_corpus()
    if not corpus_texts:
        return []

    tokenized_corpus = [text.lower().split() for text in corpus_texts]
    bm25 = BM25Okapi(tokenized_corpus)
    tokenized_query = query.lower().split()
    scores = bm25.get_scores(tokenized_query)

    ranked = sorted(
        zip(corpus_ids, scores.tolist()),
        key=lambda x: x[1],
        reverse=True,
    )
    return ranked[:k]
