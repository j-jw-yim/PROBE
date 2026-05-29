"""Deterministic synthetic user generation.

Each user has a coherent taste: visible preferences (style/scent/disliked/brands)
plus a HIDDEN ground-truth taste vector used only for personalization evaluation.
The hidden vector is intentionally a superset/refinement of visible prefs so we
can measure whether agents recover latent taste, not just restate stated taste.
"""

from __future__ import annotations

from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.schemas import Brand, User
from kint_probe.utils.hashing import short_id
from kint_probe.utils.seed import derive_seed, make_rng

_PRICE_SENSITIVITY = ("low", "medium", "high")


def generate_users(
    brands: list[Brand], n: int = 100, *, seed: int = 42
) -> list[User]:
    """Generate ``n`` deterministic users with hidden taste vectors."""
    users: list[User] = []
    brand_ids = [b.brand_id for b in brands]
    for i in range(n):
        u_rng = make_rng(derive_seed(seed, "user", i))

        style_prefs = sorted(
            u_rng.sample(list(fo.STYLE_TAGS), k=u_rng.randint(2, 4))
        )
        # Scent preferences expressed as families.
        scent_prefs = sorted(
            u_rng.sample(list(fo.SCENT_FAMILIES), k=u_rng.randint(1, 3))
        )
        disliked = sorted(u_rng.sample(list(fo.NOTES), k=u_rng.randint(1, 3)))
        price_sensitivity = u_rng.choice(_PRICE_SENSITIVITY)
        preferred_brands = (
            sorted(u_rng.sample(brand_ids, k=min(len(brand_ids), u_rng.randint(0, 3))))
            if brand_ids
            else []
        )

        # Hidden taste vector: derived from prefs (as tags) plus latent notes the
        # user gravitates toward but did not explicitly state.
        latent_notes: list[str] = []
        for fam in scent_prefs:
            latent_notes += list(fo.FAMILY_NOTE_AFFINITY.get(fam, ()))[:2]
        latent_notes = [n for n in latent_notes if n not in disliked]
        hidden = (
            [f"family:{f}" for f in scent_prefs]
            + [f"style:{s}" for s in style_prefs]
            + [f"note:{n}" for n in sorted(set(latent_notes))]
        )

        users.append(
            User(
                user_id=short_id("user", seed, i),
                style_preferences=style_prefs,
                scent_preferences=scent_prefs,
                disliked_notes=disliked,
                price_sensitivity=price_sensitivity,
                preferred_brands=preferred_brands,
                hidden_taste_vector_tags=sorted(set(hidden)),
            )
        )
    users.sort(key=lambda u: u.user_id)
    return users


__all__ = ["generate_users"]
