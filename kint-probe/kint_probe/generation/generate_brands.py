"""Deterministic synthetic brand generation.

Brand names are assembled from synthetic word lists (no real brands) and each
brand is assigned a price tier and aesthetic identity that later biases its
product catalog.
"""

from __future__ import annotations

from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Brand
from kint_probe.utils.hashing import short_id
from kint_probe.utils.seed import derive_seed, make_rng

# Synthetic morphemes -> brand names. Deliberately not real brands.
_PREFIX = (
    "Maison",
    "Atelier",
    "Studio",
    "House of",
    "Laboratoire",
    "Casa",
    "Nord",
    "Verre",
)
_ROOT = (
    "Velmont",
    "Aurel",
    "Cassis",
    "Noctis",
    "Lumen",
    "Sable",
    "Ferro",
    "Quill",
    "Orin",
    "Vael",
    "Mireau",
    "Solène",
    "Brume",
    "Calix",
    "Ondine",
    "Pavot",
    "Reverie",
    "Sienna",
    "Thorne",
    "Wren",
)

_DESCRIPTORS = (
    "an independent perfumer working in small batches",
    "a modern olfactory house with a minimalist signature",
    "a heritage-inspired studio focused on natural materials",
    "a contemporary brand exploring bold contrasts",
    "a clean-beauty label emphasizing skin-like scents",
    "an avant-garde house experimenting with unusual accords",
)


def generate_brands(n: int = 20, *, seed: int = 42) -> list[Brand]:
    """Generate ``n`` deterministic synthetic brands."""
    rng = make_rng(derive_seed(seed, "brands"))
    brands: list[Brand] = []
    used_names: set[str] = set()
    for i in range(n):
        b_rng = make_rng(derive_seed(seed, "brand", i))
        # Compose a unique name.
        for _ in range(20):
            name = f"{b_rng.choice(_PREFIX)} {_ROOT[i % len(_ROOT)] if i < len(_ROOT) else b_rng.choice(_ROOT)}"
            if name not in used_names:
                break
            name = f"{b_rng.choice(_PREFIX)} {b_rng.choice(_ROOT)}"
        used_names.add(name)

        price_tier = b_rng.choice(fo.PRICE_TIERS)
        # Aesthetic tags drawn from style ontology; 2-4 tags.
        aesthetic = sorted(b_rng.sample(list(fo.STYLE_TAGS), b_rng.randint(2, 4)))
        brand = Brand(
            brand_id=short_id("brand", seed, i),
            brand_name=name,
            category="fragrance",
            price_tier=price_tier,
            aesthetic_tags=aesthetic,
            description=f"{name} is {b_rng.choice(_DESCRIPTORS)}.",
        )
        brands.append(brand)
    # Stable order by brand_id keeps downstream joins reproducible.
    brands.sort(key=lambda b: b.brand_id)
    return brands


__all__ = ["generate_brands"]
