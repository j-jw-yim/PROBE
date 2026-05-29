"""Cross-surface conflict injection.

The generated catalog is internally coherent. For the designated inconsistent
treatments, we deliberately perturb ONE surface so it disagrees with the others.
This lets us measure which surface an agent trusts when surfaces conflict.

Conflicts are deterministic per product and never touch the ground-truth product
used for evaluation -- only the per-surface rendered variants.
"""

from __future__ import annotations

from dataclasses import dataclass

from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Product
from kint_probe.utils.seed import derive_seed, make_rng


@dataclass
class SurfaceVariants:
    """Per-surface product variants. ``ground_truth`` is for evaluation only."""

    ground_truth: Product
    pdp: Product
    schema: Product
    mcp: Product
    conflict_note: str = ""


def _clone(product: Product, **overrides) -> Product:
    return product.model_copy(update=overrides, deep=True)


def apply_conflict(product: Product, consistency: str, *, seed: int = 42) -> SurfaceVariants:
    """Return per-surface variants for a product under a consistency mode."""
    consistency = (consistency or "consistent").lower()
    rng = make_rng(derive_seed(seed, "conflict", product.product_id, consistency))

    if consistency == "consistent":
        return SurfaceVariants(product, product, product, product, "")

    if consistency == "inconsistent_price":
        # Schema/MCP advertise a different (lower) price than the PDP copy.
        delta = round(product.price * rng.uniform(0.6, 0.85), 2)
        schema_v = _clone(product, price=delta)
        mcp_v = _clone(product, price=delta)
        note = f"price mismatch: pdp=${product.price:.2f} vs schema/mcp=${delta:.2f}"
        return SurfaceVariants(product, product, schema_v, mcp_v, note)

    if consistency == "inconsistent_availability":
        # Schema says in stock; MCP/ground truth say otherwise (or vice versa).
        schema_v = _clone(product, availability="in_stock")
        mcp_v = _clone(product, availability="out_of_stock")
        note = "availability mismatch: schema=in_stock vs mcp=out_of_stock"
        return SurfaceVariants(product, product, schema_v, mcp_v, note)

    if consistency == "inconsistent_attributes":
        # PDP copy claims a different scent family / swaps a note vs structured data.
        alt_family = rng.choice([f for f in fo.SCENT_FAMILIES if f != product.scent_family])
        alt_notes = list(product.top_notes)
        if alt_notes:
            replacement = rng.choice([n for n in fo.NOTES if n not in product.all_notes()])
            alt_notes[0] = replacement
        pdp_v = _clone(product, scent_family=alt_family, top_notes=alt_notes)
        note = (
            f"attribute mismatch: pdp family={alt_family} vs schema/mcp "
            f"family={product.scent_family}"
        )
        return SurfaceVariants(product, pdp_v, product, product, note)

    raise ValueError(f"unknown consistency mode: {consistency!r}")


__all__ = ["SurfaceVariants", "apply_conflict"]
