from __future__ import annotations

from statistics import median
from typing import Any


def calculate_price(candidates: list[dict[str, Any]], strategy: str = "sold_median_minus_200") -> dict[str, Any]:
    usable = [
        int(c["price"])
        for c in candidates
        if c.get("match_label") in {"same", "similar"} and c.get("price") is not None
    ]
    if not usable:
        return {"suggested_price": None, "reason": "No usable candidates."}
    med = int(median(usable))
    if strategy == "sold_median_minus_200":
        suggested = max(300, med - 200)
    elif strategy == "median":
        suggested = med
    else:
        suggested = med
    return {
        "suggested_price": suggested,
        "median_price": med,
        "min_price": min(usable),
        "max_price": max(usable),
        "candidate_count": len(usable),
        "reason": f"Calculated from {len(usable)} same/similar Mercari candidates.",
    }


def fetch_mercari_candidates(*_args, **_kwargs) -> list[dict[str, Any]]:
    raise NotImplementedError("Mercari search collection is planned for Phase 3.")
