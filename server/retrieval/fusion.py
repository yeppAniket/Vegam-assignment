"""Reciprocal Rank Fusion (RRF) for combining multiple ranked result lists."""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List


def reciprocal_rank_fusion(
    ranked_lists: List[List[dict]],
    k: int = 60,
    id_key: str = "chunk_id",
) -> List[dict]:
    """
    Fuse multiple ranked lists using Reciprocal Rank Fusion.

    Args:
        ranked_lists: List of ranked result lists (each item is a dict with id_key).
        k: RRF constant (default 60).
        id_key: Key to use for identifying unique items.

    Returns:
        Fused list sorted by RRF score (descending).
    """
    scores: Dict[str, float] = defaultdict(float)
    item_map: Dict[str, dict] = {}

    for ranked_list in ranked_lists:
        for rank, item in enumerate(ranked_list):
            item_id = item.get(id_key, "")
            if not item_id:
                continue
            scores[item_id] += 1.0 / (k + rank + 1)
            if item_id not in item_map:
                item_map[item_id] = item

    # Sort by fused score
    sorted_ids = sorted(scores, key=scores.get, reverse=True)

    results = []
    for item_id in sorted_ids:
        item = item_map[item_id].copy()
        item["rrf_score"] = scores[item_id]
        results.append(item)

    return results
