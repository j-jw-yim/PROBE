"""JSON-LD Product schema renderer.

Two non-empty quality levels:
  * basic : schema.org Product with name, brand, price, availability.
  * rich  : adds structured fragrance attributes, notes, occasion, season,
            aggregate rating and review summary via additionalProperty.

The output is a JSON-serializable dict (the prompt builder serializes it).
"""

from __future__ import annotations

from typing import Any

from kint_probe.schemas import Brand, Product

_AVAILABILITY_MAP = {
    "in_stock": "https://schema.org/InStock",
    "low_stock": "https://schema.org/LimitedAvailability",
    "out_of_stock": "https://schema.org/OutOfStock",
    "preorder": "https://schema.org/PreOrder",
}


def _additional_property(name: str, value: Any) -> dict[str, Any]:
    return {"@type": "PropertyValue", "name": name, "value": value}


def render_basic(product: Product, brand: Brand | None) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.name,
        "sku": product.product_id,
        "brand": {"@type": "Brand", "name": brand.brand_name if brand else product.brand_id},
        "offers": {
            "@type": "Offer",
            "price": f"{product.price:.2f}",
            "priceCurrency": "USD",
            "availability": _AVAILABILITY_MAP.get(product.availability, product.availability),
        },
    }


def render_rich(product: Product, brand: Brand | None) -> dict[str, Any]:
    schema = render_basic(product, brand)
    schema["category"] = product.category
    schema["additionalProperty"] = [
        _additional_property("scentFamily", product.scent_family),
        _additional_property("topNotes", product.top_notes),
        _additional_property("middleNotes", product.middle_notes),
        _additional_property("baseNotes", product.base_notes),
        _additional_property("intensity", product.intensity),
        _additional_property("longevity", product.longevity),
        _additional_property("occasion", product.occasion),
        _additional_property("season", product.season),
        _additional_property("styleTags", product.style_tags),
        _additional_property("genderPositioning", product.gender_positioning),
        _additional_property("sizeMl", product.size_ml),
    ]
    if product.rating is not None and product.review_count:
        schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": product.rating,
            "reviewCount": product.review_count,
        }
    if product.review_summary:
        schema["review"] = {
            "@type": "Review",
            "reviewBody": product.review_summary,
        }
    return schema


def render_schema(product: Product, quality: str, brand: Brand | None = None) -> dict[str, Any] | None:
    """Render JSON-LD at the requested quality, or None when quality == 'none'."""
    quality = (quality or "none").lower()
    if quality == "none":
        return None
    if quality == "basic":
        return render_basic(product, brand)
    if quality == "rich":
        return render_rich(product, brand)
    raise ValueError(f"unknown schema quality: {quality!r}")


__all__ = ["render_schema", "render_basic", "render_rich"]
