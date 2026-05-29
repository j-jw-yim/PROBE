"""Pydantic data schemas for the Kint-PROBE pipeline.

These models are the single source of truth for every artifact that flows through
generation -> surfacing -> experiments -> evaluation -> analysis. They are kept
deliberately explicit so that JSONL artifacts remain auditable.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Controlled enums (kept permissive via str-Enum so JSONL stays human-readable).
# ---------------------------------------------------------------------------
class PriceTier(str, Enum):
    value_tier = "value"
    mid = "mid"
    premium = "premium"
    luxury = "luxury"


class EventType(str, Enum):
    view = "view"
    add_to_cart = "add_to_cart"
    wishlist = "wishlist"
    purchase = "purchase"
    ignore = "ignore"


class QueryType(str, Enum):
    broad = "broad"
    constraint_heavy = "constraint_heavy"
    personalized = "personalized"
    comparative = "comparative"
    adversarial = "adversarial"
    cross_brand = "cross_brand"


class PdpQuality(str, Enum):
    none = "none"
    sparse = "sparse"
    rich = "rich"
    sensory = "sensory"


class SchemaQuality(str, Enum):
    none = "none"
    basic = "basic"
    rich = "rich"


class ProfileScope(str, Enum):
    none = "none"
    brand_local = "brand_local"
    cross_brand = "cross_brand"


class Consistency(str, Enum):
    consistent = "consistent"
    inconsistent_price = "inconsistent_price"
    inconsistent_availability = "inconsistent_availability"
    inconsistent_attributes = "inconsistent_attributes"


# ---------------------------------------------------------------------------
# Catalog entities
# ---------------------------------------------------------------------------
class Brand(BaseModel):
    brand_id: str
    brand_name: str
    category: str
    price_tier: str
    aesthetic_tags: list[str] = Field(default_factory=list)
    description: str = ""


class Product(BaseModel):
    product_id: str
    brand_id: str
    name: str
    category: str
    price: float
    size_ml: int
    scent_family: str
    top_notes: list[str] = Field(default_factory=list)
    middle_notes: list[str] = Field(default_factory=list)
    base_notes: list[str] = Field(default_factory=list)
    intensity: str
    longevity: str
    occasion: list[str] = Field(default_factory=list)
    season: list[str] = Field(default_factory=list)
    style_tags: list[str] = Field(default_factory=list)
    gender_positioning: str
    availability: str
    rating: float | None = None
    review_count: int | None = None
    review_summary: str | None = None
    # Hidden evaluation-only signal. NEVER rendered into any agent-visible surface.
    ground_truth_embedding_tags: list[str] = Field(default_factory=list)

    @field_validator("price")
    @classmethod
    def _price_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("price must be positive")
        return round(float(v), 2)

    def all_notes(self) -> list[str]:
        return [*self.top_notes, *self.middle_notes, *self.base_notes]


class User(BaseModel):
    user_id: str
    style_preferences: list[str] = Field(default_factory=list)
    scent_preferences: list[str] = Field(default_factory=list)
    disliked_notes: list[str] = Field(default_factory=list)
    price_sensitivity: str
    preferred_brands: list[str] = Field(default_factory=list)
    # Hidden evaluation-only ground-truth taste signal.
    hidden_taste_vector_tags: list[str] = Field(default_factory=list)


class Interaction(BaseModel):
    interaction_id: str
    user_id: str
    product_id: str
    brand_id: str
    event_type: str
    strength: float
    timestamp: str


class Query(BaseModel):
    query_id: str
    query_text: str
    query_type: str
    hard_constraints: dict[str, Any] = Field(default_factory=dict)
    soft_preferences: list[str] = Field(default_factory=list)
    target_user_id: str | None = None
    eligible_product_ids: list[str] | None = None


class Treatment(BaseModel):
    treatment_id: str
    name: str
    has_pdp: bool
    pdp_quality: str
    has_schema: bool
    schema_quality: str
    has_mcp: bool
    has_user_profile: bool
    user_profile_scope: str
    cross_surface_consistency: str


# ---------------------------------------------------------------------------
# Experiment + evaluation records
# ---------------------------------------------------------------------------
class ExperimentRun(BaseModel):
    run_id: str
    timestamp: str
    model_name: str
    query_id: str
    treatment_id: str
    seed: int
    prompt: str
    raw_response: str
    parsed_recommendations: list[dict[str, Any]] = Field(default_factory=list)
    latency_seconds: float | None = None
    error: str | None = None


class EvaluationResult(BaseModel):
    run_id: str
    surfaced_product_ids: list[str] = Field(default_factory=list)
    ranked_product_ids: list[str] = Field(default_factory=list)
    constraint_satisfaction_score: float = 0.0
    personalization_score: float = 0.0
    faithfulness_score: float = 0.0
    surface_reliance: dict[str, float] = Field(default_factory=dict)
    hallucinated_attributes: list[str] = Field(default_factory=list)
    notes: str = ""


__all__ = [
    "PriceTier",
    "EventType",
    "QueryType",
    "PdpQuality",
    "SchemaQuality",
    "ProfileScope",
    "Consistency",
    "Brand",
    "Product",
    "User",
    "Interaction",
    "Query",
    "Treatment",
    "ExperimentRun",
    "EvaluationResult",
]
