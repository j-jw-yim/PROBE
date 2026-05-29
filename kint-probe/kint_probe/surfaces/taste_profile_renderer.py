"""User taste-profile renderer.

Builds the AGENT-VISIBLE taste profile from a user's interaction history. Two
scopes:
  * brand_local : summarize interactions from a single (most-engaged) brand only.
  * cross_brand : summarize interactions across all brands.

The hidden ground-truth taste vector (``User.hidden_taste_vector_tags``) is NEVER
included here; it is reserved for personalization evaluation.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from kint_probe.schemas import Interaction, Product, User

_POSITIVE_EVENTS = {"purchase", "wishlist", "add_to_cart"}


def _weighted_counts(
    interactions: list[Interaction], products: dict[str, Product]
) -> tuple[Counter, Counter, Counter]:
    fam, notes, styles = Counter(), Counter(), Counter()
    for ix in interactions:
        if ix.event_type not in _POSITIVE_EVENTS:
            continue
        product = products.get(ix.product_id)
        if not product:
            continue
        w = ix.strength
        fam[product.scent_family] += w
        for n in product.all_notes():
            notes[n] += w
        for s in product.style_tags:
            styles[s] += w
    return fam, notes, styles


def build_taste_profile(
    user: User,
    interactions: list[Interaction],
    products: list[Product],
    scope: str,
) -> dict[str, Any] | None:
    """Return a visible taste-profile dict, or None when scope == 'none'."""
    scope = (scope or "none").lower()
    if scope == "none":
        return None

    product_index = {p.product_id: p for p in products}
    user_ix = [ix for ix in interactions if ix.user_id == user.user_id]

    if scope == "brand_local":
        if user_ix:
            brand_counts = Counter(ix.brand_id for ix in user_ix)
            top_brand = brand_counts.most_common(1)[0][0]
            scoped_ix = [ix for ix in user_ix if ix.brand_id == top_brand]
        else:
            top_brand = None
            scoped_ix = []
        scope_label = f"brand_local (brand_id={top_brand})"
    elif scope == "cross_brand":
        scoped_ix = user_ix
        scope_label = "cross_brand"
    else:
        raise ValueError(f"unknown profile scope: {scope!r}")

    fam, notes, styles = _weighted_counts(scoped_ix, product_index)

    def _top(counter: Counter, k: int) -> list[str]:
        return [name for name, _ in counter.most_common(k)]

    return {
        "user_id": user.user_id,
        "scope": scope_label,
        "stated_style_preferences": user.style_preferences,
        "stated_scent_preferences": user.scent_preferences,
        "disliked_notes": user.disliked_notes,
        "price_sensitivity": user.price_sensitivity,
        "inferred_top_families": _top(fam, 3),
        "inferred_top_notes": _top(notes, 5),
        "inferred_top_styles": _top(styles, 3),
        "interaction_count": len(scoped_ix),
    }


__all__ = ["build_taste_profile"]
