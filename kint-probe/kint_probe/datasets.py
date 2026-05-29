"""Loading + bundling of generated catalog artifacts.

A ``Dataset`` is the in-memory bundle of all generated entities plus convenience
indices. It is consumed by the experiment runner, the MCP catalog service, and
the evaluators so they all share one consistent view of the catalog.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from kint_probe.schemas import Brand, Interaction, Product, Query, Treatment, User
from kint_probe.utils.io import PATHS, read_jsonl_as


@dataclass
class Dataset:
    brands: list[Brand] = field(default_factory=list)
    products: list[Product] = field(default_factory=list)
    users: list[User] = field(default_factory=list)
    interactions: list[Interaction] = field(default_factory=list)
    queries: list[Query] = field(default_factory=list)
    treatments: list[Treatment] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.brand_index = {b.brand_id: b for b in self.brands}
        self.product_index = {p.product_id: p for p in self.products}
        self.user_index = {u.user_id: u for u in self.users}
        self.query_index = {q.query_id: q for q in self.queries}
        self.treatment_index = {t.treatment_id: t for t in self.treatments}
        self.treatment_by_name = {t.name: t for t in self.treatments}

    def brand_for_product(self, product_id: str) -> Brand | None:
        p = self.product_index.get(product_id)
        return self.brand_index.get(p.brand_id) if p else None


def load_dataset(generated_dir: Path | str | None = None) -> Dataset:
    """Load all generated JSONL artifacts into a ``Dataset``."""
    gd = Path(generated_dir) if generated_dir else PATHS.generated
    return Dataset(
        brands=read_jsonl_as(gd / "brands.jsonl", Brand),
        products=read_jsonl_as(gd / "products.jsonl", Product),
        users=read_jsonl_as(gd / "users.jsonl", User),
        interactions=read_jsonl_as(gd / "interactions.jsonl", Interaction),
        queries=read_jsonl_as(gd / "queries.jsonl", Query),
        treatments=read_jsonl_as(gd / "treatments.jsonl", Treatment),
    )


__all__ = ["Dataset", "load_dataset"]
