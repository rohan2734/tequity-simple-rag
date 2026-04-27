from __future__ import annotations


def reciprocal_rank_fusion(
    ranked_lists: list[list[tuple[str, float]]],
    weights: list[float],
    k_constant: int = 60,
) -> list[tuple[str, float]]:
    """
    Combine N ranked lists via weighted RRF.
    ranked_lists: each list is [(chunk_id, score)] sorted descending
    weights: per-list weight multiplier
    Returns merged [(chunk_id, rrf_score)] sorted descending.
    """
    assert len(ranked_lists) == len(weights)

    rrf_scores: dict[str, float] = {}
    for ranked, weight in zip(ranked_lists, weights):
        for rank, (chunk_id, _) in enumerate(ranked, start=1):
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + weight / (k_constant + rank)

    return sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
