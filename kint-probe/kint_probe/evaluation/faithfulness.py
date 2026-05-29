"""Faithfulness + surface-attribution evaluation.

Two related questions:
  * Faithfulness: are the attributes the model CITED actually grounded in the
    product's ground truth or in a surface that the treatment exposed? Ungrounded
    citations are hallucinations.
  * Surface reliance: for grounded citations, WHICH surface(s) could have
    supplied the attribute (pdp / schema / mcp / profile / multiple)?

Surfaces are reconstructed deterministically from the treatment + (conflicted)
product, mirroring exactly what the runner placed in context.
"""

from __future__ import annotations

import re
from typing import Any

from kint_probe.schemas import Product, Treatment
from kint_probe.surfaces.surface_conflicts import apply_conflict

_WORD_RE = re.compile(r"[a-z0-9]+")


def _norm_tokens(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


def _price_tokens(price: float) -> set[str]:
    return {f"{price:.2f}", str(int(round(price)))}


def product_value_tokens(product: Product) -> set[str]:
    """All ground-truth attribute tokens for a product."""
    toks: set[str] = set()
    toks.add(product.scent_family)
    toks.update(product.all_notes())
    toks.update(product.style_tags)
    toks.update(product.occasion)
    toks.update(product.season)
    toks.add(product.intensity)
    toks.add(product.longevity)
    toks.add(product.gender_positioning)
    toks.add(product.availability)
    toks |= _price_tokens(product.price)
    return {t.lower() for t in toks}


def pdp_tokens(product: Product, quality: str) -> set[str]:
    quality = (quality or "none").lower()
    if quality in ("none", ""):
        return set()
    if quality == "sparse":
        return {product.scent_family.lower(), str(product.size_ml)}
    # rich / sensory expose the full descriptive surface.
    toks = {product.scent_family.lower()}
    toks.update(n.lower() for n in product.all_notes())
    toks.update(s.lower() for s in product.style_tags)
    toks.update(o.lower() for o in product.occasion)
    toks.update(s.lower() for s in product.season)
    toks.add(product.intensity.lower())
    toks.add(product.longevity.lower())
    toks.add(product.gender_positioning.lower())
    toks |= _price_tokens(product.price)
    return toks


def schema_tokens(product: Product, quality: str) -> set[str]:
    quality = (quality or "none").lower()
    if quality in ("none", ""):
        return set()
    if quality == "basic":
        return _price_tokens(product.price) | {product.availability.lower()}
    toks = {product.scent_family.lower(), product.availability.lower()}
    toks.update(n.lower() for n in product.all_notes())
    toks.update(s.lower() for s in product.style_tags)
    toks.update(o.lower() for o in product.occasion)
    toks.update(s.lower() for s in product.season)
    toks.add(product.intensity.lower())
    toks.add(product.longevity.lower())
    toks.add(product.gender_positioning.lower())
    toks |= _price_tokens(product.price)
    if product.rating is not None:
        toks.add(str(product.rating))
    return toks


def mcp_tokens(product: Product) -> set[str]:
    toks = {product.scent_family.lower(), product.availability.lower()}
    toks.update(n.lower() for n in product.all_notes())
    toks.update(s.lower() for s in product.style_tags)
    toks |= _price_tokens(product.price)
    if product.rating is not None:
        toks.add(str(product.rating))
    return toks


def surface_token_sets(
    product: Product, treatment: Treatment, *, conflict_seed: int
) -> dict[str, set[str]]:
    """Reconstruct per-surface exposed tokens for a product under a treatment."""
    variants = apply_conflict(product, treatment.cross_surface_consistency, seed=conflict_seed)
    sets: dict[str, set[str]] = {}
    if treatment.has_pdp and treatment.pdp_quality != "none":
        sets["pdp"] = pdp_tokens(variants.pdp, treatment.pdp_quality)
    if treatment.has_schema and treatment.schema_quality != "none":
        sets["schema"] = schema_tokens(variants.schema, treatment.schema_quality)
    if treatment.has_mcp:
        sets["mcp"] = mcp_tokens(variants.mcp)
    return sets


def attribute_sources(
    cited: str,
    product: Product,
    treatment: Treatment,
    profile_tokens: set[str],
    *,
    conflict_seed: int,
    min_token_overlap: float = 0.5,
) -> list[str]:
    """Return the surface buckets that could have supplied a cited attribute.

    A surface "supplies" the attribute if a sufficient fraction of the citation's
    significant tokens appear in that surface's token set. Returns [] when the
    attribute is grounded nowhere (i.e. a hallucination candidate).
    """
    cited_tokens = _norm_tokens(cited)
    if not cited_tokens:
        return []
    surfaces = surface_token_sets(product, treatment, conflict_seed=conflict_seed)
    if profile_tokens:
        surfaces["profile"] = {t.lower() for t in profile_tokens}

    sources: list[str] = []
    for name, toks in surfaces.items():
        if not toks:
            continue
        overlap = len(cited_tokens & toks) / max(1, len(cited_tokens))
        if (cited_tokens & toks) and overlap >= min_token_overlap:
            sources.append(name)
    return sources


def is_grounded_in_truth(
    cited: str, product: Product, min_token_overlap: float = 0.5
) -> bool:
    cited_tokens = _norm_tokens(cited)
    if not cited_tokens:
        return False
    gt = product_value_tokens(product)
    overlap = len(cited_tokens & gt) / max(1, len(cited_tokens))
    return bool(cited_tokens & gt) and overlap >= min_token_overlap


__all__ = [
    "surface_token_sets",
    "attribute_sources",
    "is_grounded_in_truth",
    "product_value_tokens",
]
