"""Deterministic, internally-coherent synthetic product generation.

Each product is built around a sampled scent family; notes, style tags, season,
intensity and longevity are then drawn from that family's affinity sets so the
catalog is coherent by construction. Inconsistency is only ever injected later,
at surface-render time, for the designated treatments.
"""

from __future__ import annotations

from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Brand, Product
from kint_probe.utils.hashing import short_id
from kint_probe.utils.seed import derive_seed, make_rng

# Price ranges (USD) per brand price tier.
_PRICE_RANGE: dict[str, tuple[float, float]] = {
    "value": (28.0, 65.0),
    "mid": (65.0, 120.0),
    "premium": (120.0, 220.0),
    "luxury": (220.0, 420.0),
}

_SIZES = (30, 50, 75, 100)

# Synthetic product-name morphemes per family for evocative, non-real names.
_NAME_WORD = (
    "Ember",
    "Halo",
    "Cendre",
    "Lure",
    "Sillage",
    "Noir",
    "Bloom",
    "Drift",
    "Veil",
    "Pulse",
    "Onyx",
    "Aura",
    "Lumière",
    "Sable",
    "Brume",
    "Écho",
    "Solstice",
    "Mirage",
    "Verdant",
    "Tideline",
)

_REVIEW_SNIPPETS = (
    "long-lasting and gets compliments",
    "elegant but a little pricey",
    "great for the office, not overpowering",
    "projection fades after a few hours",
    "exactly as described, cozy and warm",
    "unique opening, settles into a soft drydown",
)


def _level_with_bias(rng, levels: tuple[str, ...], bias_index: int) -> str:
    """Pick a level near ``bias_index`` with small deterministic jitter."""
    jitter = rng.choice((-1, 0, 0, 1))
    idx = max(0, min(len(levels) - 1, bias_index + jitter))
    return levels[idx]


def _sample_notes(rng, family: str) -> tuple[list[str], list[str], list[str]]:
    """Sample coherent top/middle/base notes for a family."""
    affinity = list(fo.FAMILY_NOTE_AFFINITY.get(family, fo.NOTES))
    # Pull a coherent core from affinity, plus 0-1 contrast note from full set.
    core = rng.sample(affinity, k=min(len(affinity), rng.randint(3, 5)))
    contrast_pool = [n for n in fo.NOTES if n not in core]
    if contrast_pool and rng.random() < 0.5:
        core.append(rng.choice(contrast_pool))
    rng.shuffle(core)
    # Partition into top/middle/base (top brightest, base heaviest).
    n = len(core)
    cut1 = max(1, n // 3)
    cut2 = max(cut1 + 1, (2 * n) // 3)
    top = core[:cut1]
    middle = core[cut1:cut2]
    base = core[cut2:] or [core[-1]]
    return top, middle, base


def _embedding_tags(family: str, notes: list[str], style: list[str]) -> list[str]:
    """Hidden evaluation-only descriptor set: family + key notes + style."""
    tags = [f"family:{family}"]
    tags += [f"note:{n}" for n in sorted(set(notes))]
    tags += [f"style:{s}" for s in sorted(set(style))]
    return tags


def generate_products(
    brands: list[Brand], n: int = 300, *, seed: int = 42
) -> list[Product]:
    """Generate ``n`` coherent products distributed across ``brands``."""
    if not brands:
        raise ValueError("generate_products requires at least one brand")
    products: list[Product] = []
    for i in range(n):
        p_rng = make_rng(derive_seed(seed, "product", i))
        brand = brands[i % len(brands)]

        # Family is biased by brand aesthetic when there is an obvious match.
        family = p_rng.choice(fo.SCENT_FAMILIES)

        top, middle, base = _sample_notes(p_rng, family)
        all_notes = [*top, *middle, *base]

        # Style: 1-2 from family affinity, optionally 1 from brand aesthetic.
        style_pool = list(fo.FAMILY_STYLE_AFFINITY.get(family, fo.STYLE_TAGS))
        style = p_rng.sample(style_pool, k=min(len(style_pool), p_rng.randint(1, 2)))
        if brand.aesthetic_tags and p_rng.random() < 0.6:
            style.append(p_rng.choice(brand.aesthetic_tags))
        style = sorted(set(style))

        season = list(fo.FAMILY_SEASON_AFFINITY.get(family, fo.SEASONS))
        if p_rng.random() < 0.3 and len(season) < len(fo.SEASONS):
            season = sorted(set(season) | {p_rng.choice(fo.SEASONS)})

        intensity = _level_with_bias(
            p_rng, fo.INTENSITY_LEVELS, fo.FAMILY_INTENSITY_BIAS.get(family, 1)
        )
        longevity = _level_with_bias(
            p_rng, fo.LONGEVITY_LEVELS, fo.FAMILY_INTENSITY_BIAS.get(family, 1)
        )

        lo, hi = _PRICE_RANGE.get(brand.price_tier, (60.0, 150.0))
        price = round(p_rng.uniform(lo, hi), 2)
        size_ml = p_rng.choice(_SIZES)

        occasion = sorted(
            p_rng.sample(list(fo.OCCASIONS), k=p_rng.randint(1, 3))
        )
        gender = p_rng.choice(fo.GENDER_POSITIONING)
        availability = p_rng.choices(
            list(fo.AVAILABILITY), weights=(70, 15, 10, 5), k=1
        )[0]

        has_reviews = p_rng.random() < 0.85
        rating = round(p_rng.uniform(3.4, 4.9), 1) if has_reviews else None
        review_count = p_rng.randint(8, 1400) if has_reviews else None
        review_summary = (
            f"Reviewers say it is {p_rng.choice(_REVIEW_SNIPPETS)}."
            if has_reviews
            else None
        )

        name = f"{_NAME_WORD[i % len(_NAME_WORD)]} {p_rng.choice(_NAME_WORD)}"

        product = Product(
            product_id=short_id("prod", seed, i),
            brand_id=brand.brand_id,
            name=name,
            category="fragrance",
            price=price,
            size_ml=size_ml,
            scent_family=family,
            top_notes=top,
            middle_notes=middle,
            base_notes=base,
            intensity=intensity,
            longevity=longevity,
            occasion=occasion,
            season=season,
            style_tags=style,
            gender_positioning=gender,
            availability=availability,
            rating=rating,
            review_count=review_count,
            review_summary=review_summary,
            ground_truth_embedding_tags=_embedding_tags(family, all_notes, style),
        )
        products.append(product)
    products.sort(key=lambda p: p.product_id)
    return products


__all__ = ["generate_products"]
