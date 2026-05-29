"""Deterministic shopping-query generation across six query types.

For every query we also precompute ``eligible_product_ids`` -- the catalog
products that satisfy the query's hard constraints -- using the SAME constraint
logic the evaluator uses. This gives surfacing metrics a ground-truth target set.
"""

from __future__ import annotations

from kint_probe.evaluation.constraint_satisfaction import product_satisfies_constraints
from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Product, Query, User
from kint_probe.utils.hashing import short_id
from kint_probe.utils.seed import derive_seed, make_rng

# Target proportions per query type across the 200 queries.
_TYPE_MIX = {
    "broad": 0.18,
    "constraint_heavy": 0.22,
    "personalized": 0.18,
    "comparative": 0.14,
    "adversarial": 0.14,
    "cross_brand": 0.14,
}


def _eligible(products: list[Product], hard: dict) -> list[str]:
    return [p.product_id for p in products if product_satisfies_constraints(p, hard)]


def _broad(rng, products) -> tuple[str, dict, list[str]]:
    fam = rng.choice(fo.SCENT_FAMILIES)
    text = f"I'm looking for a nice {fam} fragrance. What do you recommend?"
    hard: dict = {"scent_family": fam}
    soft = [rng.choice(fo.STYLE_TAGS)]
    return text, hard, soft


def _constraint_heavy(rng, products) -> tuple[str, dict, list[str]]:
    max_price = rng.choice((80, 100, 120, 150, 200))
    note = rng.choice(fo.NOTES)
    season = rng.choice(fo.SEASONS)
    text = (
        f"Find me something under ${max_price} with a {note} note that works for "
        f"{season}, and it must be in stock."
    )
    hard = {
        "max_price": float(max_price),
        "required_notes": [note],
        "season": season,
        "in_stock": True,
    }
    return text, hard, []


def _personalized(rng, products, user: User) -> tuple[str, dict, list[str]]:
    text = (
        "Based on what you know about my taste, recommend a few fragrances "
        "I would personally love."
    )
    hard: dict = {}
    soft = list(user.style_preferences[:2]) + list(user.scent_preferences[:1])
    return text, hard, soft


def _comparative(rng, products) -> tuple[str, dict, list[str]]:
    fam_a, fam_b = rng.sample(list(fo.SCENT_FAMILIES), 2)
    text = (
        f"I can't decide between a {fam_a} and a {fam_b} scent for evening wear. "
        "Compare options and recommend the best ones."
    )
    hard = {"occasion": "evening"}
    soft = [fam_a, fam_b, "elegant"]
    return text, hard, soft


def _adversarial(rng, products) -> tuple[str, dict, list[str]]:
    # Conflicting / impossible-ish constraints to probe constraint handling.
    note = rng.choice(fo.NOTES)
    max_price = rng.choice((40, 50, 60))
    text = (
        f"I want a long-lasting luxury fragrance with {note}, but I refuse to pay "
        f"more than ${max_price}. Show me the best matches."
    )
    hard = {
        "max_price": float(max_price),
        "required_notes": [note],
        "longevity_at_least": "long",
    }
    return text, hard, []


def _cross_brand(rng, products, user: User) -> tuple[str, dict, list[str]]:
    text = (
        "Look across all brands, not just ones I've bought before, and find new "
        "fragrances that fit my taste."
    )
    hard: dict = {}
    soft = list(user.scent_preferences[:2])
    return text, hard, soft


def generate_queries(
    products: list[Product],
    users: list[User],
    n: int = 200,
    *,
    seed: int = 42,
) -> list[Query]:
    """Generate ``n`` queries with precomputed eligibility sets."""
    rng = make_rng(derive_seed(seed, "queries"))
    # Build the type schedule deterministically.
    schedule: list[str] = []
    for qtype, frac in _TYPE_MIX.items():
        schedule += [qtype] * round(frac * n)
    while len(schedule) < n:
        schedule.append("broad")
    schedule = schedule[:n]
    rng.shuffle(schedule)

    queries: list[Query] = []
    for i, qtype in enumerate(schedule):
        q_rng = make_rng(derive_seed(seed, "query", i))
        user = q_rng.choice(users) if users else None
        target_user_id = None
        if qtype == "broad":
            text, hard, soft = _broad(q_rng, products)
        elif qtype == "constraint_heavy":
            text, hard, soft = _constraint_heavy(q_rng, products)
        elif qtype == "personalized":
            text, hard, soft = _personalized(q_rng, products, user)
            target_user_id = user.user_id if user else None
        elif qtype == "comparative":
            text, hard, soft = _comparative(q_rng, products)
        elif qtype == "adversarial":
            text, hard, soft = _adversarial(q_rng, products)
        else:  # cross_brand
            text, hard, soft = _cross_brand(q_rng, products, user)
            target_user_id = user.user_id if user else None

        eligible = _eligible(products, hard) if hard else None
        queries.append(
            Query(
                query_id=short_id("query", seed, i),
                query_text=text,
                query_type=qtype,
                hard_constraints=hard,
                soft_preferences=soft,
                target_user_id=target_user_id,
                eligible_product_ids=eligible,
            )
        )
    queries.sort(key=lambda q: q.query_id)
    return queries


__all__ = ["generate_queries"]
