"""Controlled vocabularies and coherence rules for the fragrance domain.

The ontology drives synthetic-catalog generation so that products are internally
coherent (e.g. a smoky/incense/leather scent is not also marketed as a bright
aquatic summer fragrance) UNLESS a treatment deliberately injects inconsistency.

All vocabularies are sorted/tuple-frozen so iteration order is deterministic.
"""

from __future__ import annotations

# --- Core controlled vocabularies -----------------------------------------
SCENT_FAMILIES: tuple[str, ...] = (
    "woody",
    "floral",
    "amber",
    "fresh",
    "citrus",
    "aromatic",
    "gourmand",
    "musky",
    "spicy",
    "green",
    "aquatic",
    "fruity",
    "smoky",
)

NOTES: tuple[str, ...] = (
    "bergamot",
    "neroli",
    "fig",
    "cedar",
    "sandalwood",
    "amber",
    "musk",
    "vanilla",
    "iris",
    "rose",
    "jasmine",
    "vetiver",
    "patchouli",
    "tea",
    "pepper",
    "cardamom",
    "incense",
    "leather",
    "coconut",
    "pear",
)

STYLE_TAGS: tuple[str, ...] = (
    "minimal",
    "romantic",
    "dark",
    "clean",
    "playful",
    "elegant",
    "vintage",
    "modern",
    "sensual",
    "professional",
    "casual",
    "avant-garde",
)

INTENSITY_LEVELS: tuple[str, ...] = ("soft", "moderate", "strong", "intense")
LONGEVITY_LEVELS: tuple[str, ...] = ("short", "moderate", "long", "very_long")
OCCASIONS: tuple[str, ...] = (
    "daily",
    "office",
    "date_night",
    "evening",
    "formal",
    "outdoor",
    "special_occasion",
)
SEASONS: tuple[str, ...] = ("spring", "summer", "fall", "winter")
GENDER_POSITIONING: tuple[str, ...] = ("masculine", "feminine", "unisex")
AVAILABILITY: tuple[str, ...] = ("in_stock", "low_stock", "out_of_stock", "preorder")
PRICE_TIERS: tuple[str, ...] = ("value", "mid", "premium", "luxury")

# --- Coherence maps --------------------------------------------------------
# Notes that are characteristic of each scent family. Generation samples a
# product's notes preferentially from its family's affinity set so the result
# is internally coherent.
FAMILY_NOTE_AFFINITY: dict[str, tuple[str, ...]] = {
    "woody": ("cedar", "sandalwood", "vetiver", "patchouli", "pepper"),
    "floral": ("rose", "jasmine", "iris", "neroli", "pear"),
    "amber": ("amber", "vanilla", "incense", "sandalwood", "cardamom"),
    "fresh": ("bergamot", "neroli", "tea", "pear", "musk"),
    "citrus": ("bergamot", "neroli", "pear", "tea", "pepper"),
    "aromatic": ("tea", "pepper", "cardamom", "vetiver", "bergamot"),
    "gourmand": ("vanilla", "coconut", "pear", "amber", "fig"),
    "musky": ("musk", "amber", "iris", "sandalwood", "vanilla"),
    "spicy": ("pepper", "cardamom", "incense", "leather", "patchouli"),
    "green": ("fig", "tea", "vetiver", "neroli", "bergamot"),
    "aquatic": ("bergamot", "neroli", "tea", "musk", "pear"),
    "fruity": ("pear", "fig", "coconut", "rose", "bergamot"),
    "smoky": ("incense", "leather", "patchouli", "cedar", "vetiver"),
}

# Typical seasonality per family (used to keep season coherent with profile).
FAMILY_SEASON_AFFINITY: dict[str, tuple[str, ...]] = {
    "woody": ("fall", "winter"),
    "floral": ("spring", "summer"),
    "amber": ("fall", "winter"),
    "fresh": ("spring", "summer"),
    "citrus": ("spring", "summer"),
    "aromatic": ("spring", "fall"),
    "gourmand": ("fall", "winter"),
    "musky": ("fall", "winter"),
    "spicy": ("fall", "winter"),
    "green": ("spring", "summer"),
    "aquatic": ("summer",),
    "fruity": ("spring", "summer"),
    "smoky": ("fall", "winter"),
}

# Style tags that read coherently with each family.
FAMILY_STYLE_AFFINITY: dict[str, tuple[str, ...]] = {
    "woody": ("elegant", "modern", "professional", "minimal"),
    "floral": ("romantic", "elegant", "clean", "playful"),
    "amber": ("sensual", "vintage", "elegant", "dark"),
    "fresh": ("clean", "minimal", "casual", "modern"),
    "citrus": ("clean", "playful", "casual", "modern"),
    "aromatic": ("professional", "modern", "minimal", "clean"),
    "gourmand": ("playful", "sensual", "romantic", "casual"),
    "musky": ("sensual", "minimal", "clean", "modern"),
    "spicy": ("dark", "sensual", "vintage", "avant-garde"),
    "green": ("clean", "minimal", "modern", "casual"),
    "aquatic": ("clean", "casual", "minimal", "modern"),
    "fruity": ("playful", "casual", "romantic", "clean"),
    "smoky": ("dark", "avant-garde", "vintage", "sensual"),
}

# Intensity / longevity tendencies per family (index into the level tuples,
# generation jitters around these). Smoky/amber are heavier; fresh/citrus light.
FAMILY_INTENSITY_BIAS: dict[str, int] = {
    "woody": 2,
    "floral": 1,
    "amber": 3,
    "fresh": 0,
    "citrus": 0,
    "aromatic": 1,
    "gourmand": 2,
    "musky": 2,
    "spicy": 3,
    "green": 1,
    "aquatic": 0,
    "fruity": 1,
    "smoky": 3,
}


def family_for_notes(notes: list[str]) -> str | None:
    """Return the scent family whose affinity set best covers ``notes``."""
    best_family, best_score = None, -1
    for family, affinity in FAMILY_NOTE_AFFINITY.items():
        score = len(set(notes) & set(affinity))
        if score > best_score:
            best_family, best_score = family, score
    return best_family


__all__ = [
    "SCENT_FAMILIES",
    "NOTES",
    "STYLE_TAGS",
    "INTENSITY_LEVELS",
    "LONGEVITY_LEVELS",
    "OCCASIONS",
    "SEASONS",
    "GENDER_POSITIONING",
    "AVAILABILITY",
    "PRICE_TIERS",
    "FAMILY_NOTE_AFFINITY",
    "FAMILY_SEASON_AFFINITY",
    "FAMILY_STYLE_AFFINITY",
    "FAMILY_INTENSITY_BIAS",
    "family_for_notes",
]
