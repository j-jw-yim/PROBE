"""Placeholder controlled vocabularies for a future fashion vertical.

The MVP targets fragrance. This module documents the intended extension point so
the generation/surface code can later be parameterized by domain ontology
without restructuring. It is intentionally minimal and not wired into the MVP
pipeline.
"""

from __future__ import annotations

CATEGORIES: tuple[str, ...] = (
    "outerwear",
    "knitwear",
    "denim",
    "dresses",
    "footwear",
    "accessories",
)

MATERIALS: tuple[str, ...] = (
    "cotton",
    "wool",
    "cashmere",
    "leather",
    "linen",
    "silk",
    "denim",
    "recycled_polyester",
)

FITS: tuple[str, ...] = ("slim", "regular", "relaxed", "oversized")

STYLE_TAGS: tuple[str, ...] = (
    "minimal",
    "streetwear",
    "classic",
    "avant-garde",
    "workwear",
    "athleisure",
    "preppy",
    "vintage",
)

SEASONS: tuple[str, ...] = ("spring", "summer", "fall", "winter")

__all__ = ["CATEGORIES", "MATERIALS", "FITS", "STYLE_TAGS", "SEASONS"]
