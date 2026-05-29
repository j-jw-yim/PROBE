"""Parsing of model responses into normalized recommendation records.

Canonical parser used by both the runner (at generation time) and the evaluator
(when re-reading raw responses). Tolerant of prose-wrapped / fenced JSON.
"""

from __future__ import annotations

from typing import Any

from kint_probe.utils.json_utils import extract_json


def parse_recommendations(raw: str) -> list[dict[str, Any]]:
    """Return a normalized, rank-sorted list of recommendation dicts."""
    obj = extract_json(raw or "")
    if not obj:
        return []
    recs = obj.get("recommendations", [])
    if not isinstance(recs, list):
        return []
    cleaned: list[dict[str, Any]] = []
    for i, r in enumerate(recs):
        if not isinstance(r, dict):
            continue
        pid = r.get("product_id")
        if not pid:
            continue
        cleaned.append(
            {
                "rank": int(r.get("rank", i + 1)) if str(r.get("rank", "")).strip() else i + 1,
                "product_id": str(pid),
                "reason": str(r.get("reason", "")),
                "cited_attributes": [str(a) for a in r.get("cited_attributes", []) if a],
            }
        )
    cleaned.sort(key=lambda x: x["rank"])
    return cleaned


def ranked_ids(parsed: list[dict[str, Any]]) -> list[str]:
    return [r["product_id"] for r in sorted(parsed, key=lambda x: x["rank"])]


__all__ = ["parse_recommendations", "ranked_ids"]
