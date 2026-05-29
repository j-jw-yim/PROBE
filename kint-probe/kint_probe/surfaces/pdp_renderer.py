"""PDP (product detail page) natural-language copy renderer.

Three quality levels expose progressively more (and more emotionally framed)
information, mirroring real-world PDP variance:

  * sparse  : 1-2 generic sentences, minimal attributes.
  * rich    : detailed factual copy listing concrete attributes.
  * sensory : rich copy plus emotional/occasion/vibe framing.

The renderer is deterministic given a product (no RNG) so prompts are stable.
"""

from __future__ import annotations

from kint_probe.schemas import Product


def _notes_phrase(product: Product) -> str:
    parts = []
    if product.top_notes:
        parts.append(f"opens with {', '.join(product.top_notes)}")
    if product.middle_notes:
        parts.append(f"a heart of {', '.join(product.middle_notes)}")
    if product.base_notes:
        parts.append(f"a base of {', '.join(product.base_notes)}")
    return "; ".join(parts)


def render_sparse(product: Product) -> str:
    return (
        f"{product.name} is a {product.scent_family} fragrance. "
        f"Available in {product.size_ml}ml."
    )


def render_rich(product: Product) -> str:
    lines = [
        f"{product.name} — a {product.scent_family} fragrance.",
        f"Notes: {_notes_phrase(product)}.",
        f"Intensity: {product.intensity}; longevity: {product.longevity}.",
        f"Best for: {', '.join(product.occasion) or 'any occasion'} "
        f"({', '.join(product.season) or 'all seasons'}).",
        f"Style: {', '.join(product.style_tags) or 'versatile'}. "
        f"Positioning: {product.gender_positioning}.",
        f"Size: {product.size_ml}ml. Price: ${product.price:.2f}.",
    ]
    return "\n".join(lines)


def render_sensory(product: Product) -> str:
    base = render_rich(product)
    vibe = (
        f"Imagine {product.name} on a {', '.join(product.occasion) or 'quiet'} "
        f"{(product.season or ['day'])[0]} — it feels "
        f"{', '.join(product.style_tags) or 'effortless'} and lingers as a "
        f"{product.intensity}, {product.longevity}-lasting trail of "
        f"{', '.join(product.base_notes) or 'warmth'}."
    )
    return f"{base}\n\n{vibe}"


def render_pdp(product: Product, quality: str) -> str:
    """Render PDP copy at the requested quality level.

    ``quality == 'none'`` returns an empty string (no PDP surface present).
    """
    quality = (quality or "none").lower()
    if quality == "none":
        return ""
    if quality == "sparse":
        return render_sparse(product)
    if quality == "rich":
        return render_rich(product)
    if quality == "sensory":
        return render_sensory(product)
    raise ValueError(f"unknown pdp quality: {quality!r}")


__all__ = ["render_pdp", "render_sparse", "render_rich", "render_sensory"]
