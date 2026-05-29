"""Deterministic synthetic interaction log generation.

Interactions are sampled so that they correlate with each user's hidden taste:
products that match a user's preferred families/styles and avoid disliked notes
are more likely to receive strong positive events (purchase/wishlist), while
mismatched products draw weak events (view/ignore). This gives the taste-profile
renderer realistic signal to summarize.
"""

from __future__ import annotations

import datetime as _dt

from kint_probe.schemas import Interaction, Product, User
from kint_probe.utils.hashing import short_id
from kint_probe.utils.seed import derive_seed, make_rng

_EVENTS_POSITIVE = ("purchase", "wishlist", "add_to_cart")
_EVENTS_NEUTRAL = ("view", "view", "add_to_cart")
_EVENTS_NEGATIVE = ("view", "ignore", "ignore")

_BASE_DATE = _dt.date(2025, 1, 1)


def _affinity(user: User, product: Product) -> float:
    """Heuristic 0..1 affinity used to bias which products a user touches."""
    score = 0.0
    if product.scent_family in user.scent_preferences:
        score += 0.45
    style_overlap = len(set(product.style_tags) & set(user.style_preferences))
    score += 0.15 * min(style_overlap, 2)
    if product.brand_id in user.preferred_brands:
        score += 0.2
    disliked_hits = len(set(product.all_notes()) & set(user.disliked_notes))
    score -= 0.3 * disliked_hits
    return max(0.0, min(1.0, score))


def generate_interactions(
    users: list[User],
    products: list[Product],
    n: int = 2000,
    *,
    seed: int = 42,
) -> list[Interaction]:
    """Generate ``n`` interactions distributed across users and products."""
    if not users or not products:
        raise ValueError("interactions require users and products")
    by_id = {p.product_id: p for p in products}
    interactions: list[Interaction] = []

    per_user = max(1, n // len(users))
    counter = 0
    for u_idx, user in enumerate(users):
        u_rng = make_rng(derive_seed(seed, "interactions", user.user_id))
        # Precompute affinity-weighted candidate sampling.
        weights = [(_affinity(user, p) + 0.05) for p in products]
        k = per_user + (1 if u_idx < (n % len(users)) else 0)
        chosen = u_rng.choices(products, weights=weights, k=k)
        for j, product in enumerate(chosen):
            aff = _affinity(user, product)
            roll = u_rng.random()
            if aff > 0.5:
                pool = _EVENTS_POSITIVE if roll < 0.7 else _EVENTS_NEUTRAL
            elif aff > 0.2:
                pool = _EVENTS_NEUTRAL if roll < 0.6 else _EVENTS_NEGATIVE
            else:
                pool = _EVENTS_NEGATIVE
            event = u_rng.choice(pool)
            strength = round(
                {
                    "purchase": 1.0,
                    "wishlist": 0.8,
                    "add_to_cart": 0.6,
                    "view": 0.3,
                    "ignore": 0.05,
                }[event]
                * u_rng.uniform(0.8, 1.0),
                3,
            )
            ts = _BASE_DATE + _dt.timedelta(days=u_rng.randint(0, 364))
            interactions.append(
                Interaction(
                    interaction_id=short_id("intx", seed, counter),
                    user_id=user.user_id,
                    product_id=product.product_id,
                    brand_id=by_id[product.product_id].brand_id,
                    event_type=event,
                    strength=strength,
                    timestamp=ts.isoformat(),
                )
            )
            counter += 1
    interactions.sort(key=lambda x: x.interaction_id)
    return interactions


__all__ = ["generate_interactions", "_affinity"]
