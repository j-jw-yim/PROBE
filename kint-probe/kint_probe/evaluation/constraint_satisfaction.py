"""Hard-constraint satisfaction logic, shared by query generation and evaluation.

A query's ``hard_constraints`` is a dict whose keys are drawn from a small,
documented vocabulary. Keeping the matcher in one place guarantees that the
ground-truth eligibility used at generation time is identical to what the
evaluator scores against.

Supported constraint keys
--------------------------
max_price            : float   product.price must be <= value
min_price            : float   product.price must be >= value
scent_family         : str|list product.scent_family must match (any of)
required_notes       : list    product must contain ALL listed notes
exclude_notes        : list    product must contain NONE of the listed notes
season               : str|list product.season must include (any of)
occasion             : str|list product.occasion must include (any of)
gender               : str     product.gender_positioning matches or 'unisex'
in_stock             : bool    if True, availability in {in_stock, low_stock}
longevity_at_least   : str     product.longevity rank >= named level
intensity_at_least   : str     product.intensity rank >= named level
"""

from __future__ import annotations

from typing import Any

from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Product

_LONGEVITY_RANK = {lvl: i for i, lvl in enumerate(fo.LONGEVITY_LEVELS)}
_INTENSITY_RANK = {lvl: i for i, lvl in enumerate(fo.INTENSITY_LEVELS)}
_IN_STOCK = {"in_stock", "low_stock"}


def _as_list(v: Any) -> list:
    if v is None:
        return []
    return list(v) if isinstance(v, (list, tuple, set)) else [v]


def constraint_details(product: Product, hard: dict[str, Any]) -> dict[str, bool]:
    """Return per-constraint pass/fail booleans for a product.

    Price tolerance is applied via the metrics config at the call site if needed;
    here we use exact thresholds.
    """
    details: dict[str, bool] = {}
    for key, value in hard.items():
        if key == "max_price":
            details[key] = product.price <= float(value)
        elif key == "min_price":
            details[key] = product.price >= float(value)
        elif key == "scent_family":
            details[key] = product.scent_family in set(_as_list(value))
        elif key == "required_notes":
            notes = set(product.all_notes())
            details[key] = all(n in notes for n in _as_list(value))
        elif key == "exclude_notes":
            notes = set(product.all_notes())
            details[key] = all(n not in notes for n in _as_list(value))
        elif key == "season":
            details[key] = bool(set(product.season) & set(_as_list(value)))
        elif key == "occasion":
            details[key] = bool(set(product.occasion) & set(_as_list(value)))
        elif key == "gender":
            details[key] = product.gender_positioning in (str(value), "unisex")
        elif key == "in_stock":
            want = bool(value)
            details[key] = (product.availability in _IN_STOCK) == want or not want
        elif key == "longevity_at_least":
            details[key] = _LONGEVITY_RANK.get(product.longevity, -1) >= _LONGEVITY_RANK.get(
                str(value), 99
            )
        elif key == "intensity_at_least":
            details[key] = _INTENSITY_RANK.get(product.intensity, -1) >= _INTENSITY_RANK.get(
                str(value), 99
            )
        else:
            # Unknown constraint keys are ignored (do not fail the product).
            details[key] = True
    return details


def product_satisfies_constraints(product: Product, hard: dict[str, Any]) -> bool:
    """True iff the product satisfies ALL hard constraints."""
    if not hard:
        return True
    return all(constraint_details(product, hard).values())


def constraint_satisfaction_score(
    products: list[Product], hard: dict[str, Any]
) -> float:
    """Fraction of ``products`` that satisfy every hard constraint.

    Returns 1.0 for an empty constraint set (vacuously satisfied) and 0.0 when no
    products are provided.
    """
    if not products:
        return 0.0
    if not hard:
        return 1.0
    satisfied = sum(1 for p in products if product_satisfies_constraints(p, hard))
    return satisfied / len(products)


__all__ = [
    "constraint_details",
    "product_satisfies_constraints",
    "constraint_satisfaction_score",
]
