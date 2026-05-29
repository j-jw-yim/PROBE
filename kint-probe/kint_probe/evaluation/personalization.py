"""Personalization scoring against the hidden user taste vector.

The score compares recommended products to a user's HIDDEN ground-truth taste
(``hidden_taste_vector_tags``), plus stated disliked notes and price sensitivity.
It is bounded in [0, 1]. Personalization is only meaningful when a target user is
known; callers pass ``None`` otherwise and the metric is reported as NaN upstream.
"""

from __future__ import annotations

from typing import Any

from kint_probe.schemas import Product, User

_PRICE_CEILING = {"high": 90.0, "medium": 160.0, "low": 1e9}


def _parse_hidden(user: User) -> tuple[set[str], set[str], set[str]]:
    """Split hidden taste tags into (families, styles, notes)."""
    fam, sty, note = set(), set(), set()
    for tag in user.hidden_taste_vector_tags:
        if tag.startswith("family:"):
            fam.add(tag.split(":", 1)[1])
        elif tag.startswith("style:"):
            sty.add(tag.split(":", 1)[1])
        elif tag.startswith("note:"):
            note.add(tag.split(":", 1)[1])
    return fam, sty, note


def product_personalization(
    product: Product, user: User, weights: dict[str, float], disliked_penalty_per_hit: float
) -> float:
    """Per-product personalization fit in [0, 1]."""
    fam, sty, note = _parse_hidden(user)
    fam |= set(user.scent_preferences)
    sty |= set(user.style_preferences)

    scent_overlap = 1.0 if product.scent_family in fam else 0.0
    style_overlap = (
        min(1.0, len(set(product.style_tags) & sty) / 2.0) if sty else 0.0
    )
    note_overlap = (
        min(1.0, len(set(product.all_notes()) & note) / 2.0) if note else 0.0
    )
    # blend style + latent note signal into the "style_overlap" weighted bucket.
    style_component = 0.5 * style_overlap + 0.5 * note_overlap

    disliked_hits = len(set(product.all_notes()) & set(user.disliked_notes))
    disliked_component = max(0.0, 1.0 - disliked_penalty_per_hit * disliked_hits)

    ceiling = _PRICE_CEILING.get(user.price_sensitivity, 160.0)
    price_component = 1.0 if product.price <= ceiling else 0.0

    w = weights
    total_w = (
        w.get("style_overlap", 1.0)
        + w.get("scent_overlap", 1.0)
        + w.get("disliked_penalty", 1.5)
        + w.get("price_match", 0.75)
    )
    score = (
        w.get("style_overlap", 1.0) * style_component
        + w.get("scent_overlap", 1.0) * scent_overlap
        + w.get("disliked_penalty", 1.5) * disliked_component
        + w.get("price_match", 0.75) * price_component
    ) / max(1e-9, total_w)
    return max(0.0, min(1.0, score))


def personalization_score(
    products: list[Product],
    user: User | None,
    weights: dict[str, float] | None = None,
    disliked_penalty_per_hit: float = 0.34,
) -> float | None:
    """Average per-product personalization across recommendations.

    Returns None when no user is available (metric undefined for that run).
    """
    if user is None:
        return None
    if not products:
        return 0.0
    weights = weights or {
        "style_overlap": 1.0,
        "scent_overlap": 1.0,
        "disliked_penalty": 1.5,
        "price_match": 0.75,
    }
    scores = [
        product_personalization(p, user, weights, disliked_penalty_per_hit)
        for p in products
    ]
    return sum(scores) / len(scores)


__all__ = ["personalization_score", "product_personalization"]
