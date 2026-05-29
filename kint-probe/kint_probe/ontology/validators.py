"""Validation of catalog entities against the controlled ontology.

Two layers:
  * vocabulary validation: every categorical field uses an allowed value.
  * coherence validation: a product's notes/style/season/intensity are
    consistent with its declared scent family (within tolerance).

These are used by tests and by generation as a self-check.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Product, User


@dataclass
class ValidationReport:
    ok: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def fail(self, msg: str) -> None:
        self.ok = False
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def validate_product_vocab(product: Product) -> ValidationReport:
    """Check that categorical fields use ontology-allowed values."""
    r = ValidationReport()
    if product.scent_family not in fo.SCENT_FAMILIES:
        r.fail(f"{product.product_id}: scent_family {product.scent_family!r} not in ontology")
    for note in product.all_notes():
        if note not in fo.NOTES:
            r.fail(f"{product.product_id}: note {note!r} not in ontology")
    for tag in product.style_tags:
        if tag not in fo.STYLE_TAGS:
            r.fail(f"{product.product_id}: style_tag {tag!r} not in ontology")
    if product.intensity not in fo.INTENSITY_LEVELS:
        r.fail(f"{product.product_id}: intensity {product.intensity!r} not in ontology")
    if product.longevity not in fo.LONGEVITY_LEVELS:
        r.fail(f"{product.product_id}: longevity {product.longevity!r} not in ontology")
    for occ in product.occasion:
        if occ not in fo.OCCASIONS:
            r.fail(f"{product.product_id}: occasion {occ!r} not in ontology")
    for s in product.season:
        if s not in fo.SEASONS:
            r.fail(f"{product.product_id}: season {s!r} not in ontology")
    if product.gender_positioning not in fo.GENDER_POSITIONING:
        r.fail(f"{product.product_id}: gender {product.gender_positioning!r} not in ontology")
    if product.availability not in fo.AVAILABILITY:
        r.fail(f"{product.product_id}: availability {product.availability!r} not in ontology")
    return r


def validate_product_coherence(product: Product, min_note_overlap: int = 1) -> ValidationReport:
    """Check that a product's attributes cohere with its scent family.

    A coherent product should share at least ``min_note_overlap`` note with its
    family affinity set and have at least one season consistent with the family.
    """
    r = ValidationReport()
    family = product.scent_family
    affinity = set(fo.FAMILY_NOTE_AFFINITY.get(family, ()))
    overlap = len(set(product.all_notes()) & affinity)
    if overlap < min_note_overlap:
        r.fail(
            f"{product.product_id}: notes incoherent with family {family!r} "
            f"(overlap={overlap}, need>={min_note_overlap})"
        )
    season_affinity = set(fo.FAMILY_SEASON_AFFINITY.get(family, ()))
    if season_affinity and not (set(product.season) & season_affinity):
        r.warn(
            f"{product.product_id}: seasons {product.season} atypical for family {family!r}"
        )
    return r


def validate_user_vocab(user: User) -> ValidationReport:
    r = ValidationReport()
    for tag in user.style_preferences:
        if tag not in fo.STYLE_TAGS:
            r.fail(f"{user.user_id}: style pref {tag!r} not in ontology")
    for note in user.disliked_notes:
        if note not in fo.NOTES:
            r.fail(f"{user.user_id}: disliked note {note!r} not in ontology")
    return r


def validate_catalog(products: list[Product], coherent: bool = True) -> ValidationReport:
    """Aggregate validation across a product catalog."""
    agg = ValidationReport()
    for p in products:
        vr = validate_product_vocab(p)
        agg.errors.extend(vr.errors)
        if coherent:
            cr = validate_product_coherence(p)
            agg.errors.extend(cr.errors)
            agg.warnings.extend(cr.warnings)
    agg.ok = not agg.errors
    return agg


__all__ = [
    "ValidationReport",
    "validate_product_vocab",
    "validate_product_coherence",
    "validate_user_vocab",
    "validate_catalog",
]
