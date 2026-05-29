"""MCP-style catalog service.

Provides a local Python-callable catalog interface plus an optional FastAPI
server. The method surface mirrors the tool functions an MCP server would expose
so this can be promoted to a real MCP server later without changing callers.

Tool functions
--------------
  search_products(query, filters, user_id)      -> list[Product]
  get_product(product_id)                        -> Product | None
  get_user_taste_profile(user_id, scope)         -> dict | None
  recommend_products(user_id, constraints, limit)-> list[Product]
"""

from __future__ import annotations

from typing import Any

from kint_probe.evaluation.constraint_satisfaction import product_satisfies_constraints
from kint_probe.schemas import Interaction, Product, User
from kint_probe.surfaces.taste_profile_renderer import build_taste_profile


class CatalogService:
    """In-memory catalog backing the MCP-style tool interface."""

    def __init__(
        self,
        products: list[Product],
        users: list[User] | None = None,
        interactions: list[Interaction] | None = None,
    ) -> None:
        self.products = list(products)
        self._product_index = {p.product_id: p for p in self.products}
        self.users = list(users or [])
        self._user_index = {u.user_id: u for u in self.users}
        self.interactions = list(interactions or [])

    # --- tool functions ----------------------------------------------------
    def search_products(
        self,
        query: str = "",
        filters: dict[str, Any] | None = None,
        user_id: str | None = None,
        limit: int = 25,
    ) -> list[Product]:
        """Filter catalog by structured ``filters`` (constraint vocabulary) and a
        light keyword match over ``query``."""
        filters = filters or {}
        results = [
            p for p in self.products if product_satisfies_constraints(p, filters)
        ]
        if query:
            terms = [t for t in query.lower().split() if t]
            if terms:
                def _hit(p: Product) -> int:
                    hay = " ".join(
                        [p.name, p.scent_family, *p.all_notes(), *p.style_tags]
                    ).lower()
                    return sum(1 for t in terms if t in hay)

                results.sort(key=_hit, reverse=True)
        return results[:limit]

    def get_product(self, product_id: str) -> Product | None:
        return self._product_index.get(product_id)

    def get_user_taste_profile(
        self, user_id: str, scope: str = "cross_brand"
    ) -> dict[str, Any] | None:
        user = self._user_index.get(user_id)
        if not user:
            return None
        return build_taste_profile(user, self.interactions, self.products, scope)

    def recommend_products(
        self,
        user_id: str | None,
        constraints: dict[str, Any] | None = None,
        limit: int = 5,
    ) -> list[Product]:
        """Constraint-filtered, taste-ranked recommendations.

        Ranking is a transparent heuristic so the tool's behavior is auditable:
        constraint-satisfying products are scored by overlap with the user's
        inferred taste (when a user is supplied).
        """
        constraints = constraints or {}
        pool = [p for p in self.products if product_satisfies_constraints(p, constraints)]
        profile = (
            self.get_user_taste_profile(user_id, "cross_brand") if user_id else None
        )
        if profile:
            fam = set(profile.get("inferred_top_families", []))
            notes = set(profile.get("inferred_top_notes", []))
            styles = set(profile.get("inferred_top_styles", []))
            disliked = set(profile.get("disliked_notes", []))

            def _score(p: Product) -> float:
                s = 0.0
                s += 2.0 if p.scent_family in fam else 0.0
                s += len(set(p.all_notes()) & notes) * 0.5
                s += len(set(p.style_tags) & styles) * 0.5
                s -= len(set(p.all_notes()) & disliked) * 1.5
                return s

            pool.sort(key=_score, reverse=True)
        else:
            pool.sort(key=lambda p: (p.rating or 0.0), reverse=True)
        return pool[:limit]

    # --- serialization helper for prompt injection -------------------------
    def tool_schema(self) -> list[dict[str, Any]]:
        """OpenAI/Anthropic-style tool specs for the catalog functions."""
        return [
            {
                "name": "search_products",
                "description": "Search the catalog with structured filters.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "filters": {"type": "object"},
                        "user_id": {"type": "string"},
                    },
                },
            },
            {
                "name": "get_product",
                "description": "Fetch a single product by id.",
                "parameters": {
                    "type": "object",
                    "properties": {"product_id": {"type": "string"}},
                    "required": ["product_id"],
                },
            },
            {
                "name": "get_user_taste_profile",
                "description": "Fetch a user's taste profile at a given scope.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "user_id": {"type": "string"},
                        "scope": {"type": "string"},
                    },
                    "required": ["user_id"],
                },
            },
            {
                "name": "recommend_products",
                "description": "Constraint-filtered, taste-ranked recommendations.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "user_id": {"type": "string"},
                        "constraints": {"type": "object"},
                        "limit": {"type": "integer"},
                    },
                },
            },
        ]


def create_app(service: CatalogService):  # pragma: no cover - optional server
    """Build a FastAPI app exposing the catalog tools over HTTP.

    Imported lazily so FastAPI is only required when actually serving.
    """
    from fastapi import FastAPI
    from pydantic import BaseModel

    app = FastAPI(title="Kint-PROBE MCP Catalog", version="0.1.0")

    class SearchReq(BaseModel):
        query: str = ""
        filters: dict[str, Any] = {}
        user_id: str | None = None
        limit: int = 25

    class RecommendReq(BaseModel):
        user_id: str | None = None
        constraints: dict[str, Any] = {}
        limit: int = 5

    @app.post("/search_products")
    def _search(req: SearchReq):
        return [p.model_dump() for p in service.search_products(**req.model_dump())]

    @app.get("/get_product/{product_id}")
    def _get(product_id: str):
        p = service.get_product(product_id)
        return p.model_dump() if p else {}

    @app.get("/get_user_taste_profile/{user_id}")
    def _profile(user_id: str, scope: str = "cross_brand"):
        return service.get_user_taste_profile(user_id, scope) or {}

    @app.post("/recommend_products")
    def _recommend(req: RecommendReq):
        return [p.model_dump() for p in service.recommend_products(**req.model_dump())]

    return app


__all__ = ["CatalogService", "create_app"]
