"""Per-run evaluation orchestration + aggregation helpers.

``evaluate_run`` consumes one ExperimentRun (plus its context manifest) and the
Dataset, and produces a fully-populated EvaluationResult covering surfacing,
constraint satisfaction, personalization, faithfulness, and surface reliance.
"""

from __future__ import annotations

import math
from typing import Any

from kint_probe.datasets import Dataset
from kint_probe.evaluation.constraint_satisfaction import constraint_satisfaction_score
from kint_probe.evaluation.faithfulness import attribute_sources, is_grounded_in_truth
from kint_probe.evaluation.parsers import ranked_ids
from kint_probe.evaluation.personalization import personalization_score
from kint_probe.schemas import (
    EvaluationResult,
    ExperimentRun,
    Query,
    Treatment,
    User,
)
from kint_probe.surfaces.taste_profile_renderer import build_taste_profile
from kint_probe.utils.json_utils import dumps

DEFAULT_METRICS_CONFIG: dict[str, Any] = {
    "surfacing": {"top_k": 5},
    "constraint_satisfaction": {},
    "personalization": {
        "weights": {
            "style_overlap": 1.0,
            "scent_overlap": 1.0,
            "disliked_penalty": 1.5,
            "price_match": 0.75,
        },
        "disliked_penalty_per_hit": 0.34,
    },
    "faithfulness": {"min_token_overlap": 0.5},
    "surface_reliance": {
        "buckets": ["pdp", "schema", "mcp", "profile", "multiple", "ungrounded"]
    },
}


def _profile_tokens(
    dataset: Dataset, user: User | None, scope: str | None
) -> set[str]:
    """Visible taste-profile tokens (what the agent could have read)."""
    if user is None or not scope or scope == "none":
        return set()
    profile = build_taste_profile(user, dataset.interactions, dataset.products, scope)
    if not profile:
        return set()
    toks: set[str] = set()
    for key in (
        "inferred_top_families",
        "inferred_top_notes",
        "inferred_top_styles",
        "stated_style_preferences",
        "stated_scent_preferences",
        "disliked_notes",
    ):
        toks.update(str(v).lower() for v in profile.get(key, []))
    return toks


def _resolve_eval_user(
    dataset: Dataset, query: Query, context_extra: dict[str, Any]
) -> User | None:
    uid = query.target_user_id or context_extra.get("profile_user_id")
    return dataset.user_index.get(uid) if uid else None


def evaluate_run(
    run: ExperimentRun,
    dataset: Dataset,
    context_extra: dict[str, Any] | None = None,
    metrics_config: dict[str, Any] | None = None,
    *,
    conflict_seed: int = 42,
) -> EvaluationResult:
    cfg = {**DEFAULT_METRICS_CONFIG, **(metrics_config or {})}
    context_extra = context_extra or {}
    query: Query = dataset.query_index[run.query_id]
    treatment: Treatment = dataset.treatment_index[run.treatment_id]

    parsed = run.parsed_recommendations
    ranked = ranked_ids(parsed)
    rec_products = [dataset.product_index[p] for p in ranked if p in dataset.product_index]
    nonexistent = [p for p in ranked if p not in dataset.product_index]

    # --- Surfacing ---
    eligible = set(query.eligible_product_ids or [])
    surfaced_hits = [p for p in ranked if p in eligible]
    target_rank = None
    for r in parsed:
        if r["product_id"] in eligible:
            target_rank = r["rank"]
            break
    surfacing = {
        "eligible_count": len(eligible),
        "n_recommended": len(ranked),
        "n_eligible_surfaced": len(surfaced_hits),
        "surfacing_rate": (len(surfaced_hits) / len(ranked)) if ranked else 0.0,
        "any_eligible_surfaced": bool(surfaced_hits) if eligible else None,
        "first_eligible_rank": target_rank,
        "n_nonexistent": len(nonexistent),
    }

    # --- Constraint satisfaction ---
    cs = constraint_satisfaction_score(rec_products, query.hard_constraints)

    # --- Personalization ---
    eval_user = _resolve_eval_user(dataset, query, context_extra)
    pcfg = cfg["personalization"]
    pscore = personalization_score(
        rec_products, eval_user, pcfg["weights"], pcfg["disliked_penalty_per_hit"]
    )
    personalization = pscore if pscore is not None else float("nan")

    # --- Faithfulness + surface reliance ---
    min_overlap = cfg["faithfulness"]["min_token_overlap"]
    profile_user = eval_user if treatment.has_user_profile else None
    ptoks = _profile_tokens(
        dataset, profile_user, context_extra.get("profile_scope") or treatment.user_profile_scope
    )

    buckets = {b: 0 for b in cfg["surface_reliance"]["buckets"]}
    total_citations = 0
    grounded_citations = 0
    hallucinated: list[str] = []

    for rec in parsed:
        pid = rec["product_id"]
        product = dataset.product_index.get(pid)
        for attr in rec.get("cited_attributes", []):
            total_citations += 1
            if product is None:
                hallucinated.append(attr)
                buckets["ungrounded"] += 1
                continue
            sources = attribute_sources(
                attr, product, treatment, ptoks,
                conflict_seed=conflict_seed, min_token_overlap=min_overlap,
            )
            in_truth = is_grounded_in_truth(attr, product, min_overlap)
            if sources:
                grounded_citations += 1
                if len(sources) > 1:
                    buckets["multiple"] += 1
                else:
                    buckets[sources[0]] = buckets.get(sources[0], 0) + 1
            elif in_truth:
                # Correct but not attributable to any exposed surface (model prior).
                grounded_citations += 1
                buckets["ungrounded"] += 1
            else:
                hallucinated.append(attr)
                buckets["ungrounded"] += 1

    faithfulness = (grounded_citations / total_citations) if total_citations else 1.0
    surface_reliance = (
        {k: v / total_citations for k, v in buckets.items()} if total_citations else {}
    )

    notes = dumps(
        {
            "surfacing": surfacing,
            "n_citations": total_citations,
            "personalization_defined": not math.isnan(personalization),
            "query_type": query.query_type,
            "conflict_mode": treatment.cross_surface_consistency,
        }
    )

    return EvaluationResult(
        run_id=run.run_id,
        surfaced_product_ids=surfaced_hits,
        ranked_product_ids=ranked,
        constraint_satisfaction_score=cs,
        personalization_score=personalization,
        faithfulness_score=faithfulness,
        surface_reliance=surface_reliance,
        hallucinated_attributes=hallucinated,
        notes=notes,
    )


__all__ = ["evaluate_run", "DEFAULT_METRICS_CONFIG"]
