"""Experiment execution: build prompts, call agents, parse, and log.

Context construction is deterministic per query (the SAME product set is shown
across treatments and models for a given query) so that surface treatments are
the only thing that varies -- a clean basis for causal comparison. Treatments
control WHICH surfaces of those products are exposed.
"""

from __future__ import annotations

import datetime as _dt
import time
from typing import Any

from kint_probe.agents import BaseAgent, build_agent
from kint_probe.datasets import Dataset
from kint_probe.evaluation.parsers import parse_recommendations
from kint_probe.experiments.logging import RunLogger
from kint_probe.experiments.randomization import ScheduledRun
from kint_probe.schemas import ExperimentRun, Query, Treatment, User
from kint_probe.surfaces.mcp_catalog_server import CatalogService
from kint_probe.surfaces.pdp_renderer import render_pdp
from kint_probe.surfaces.schema_renderer import render_schema
from kint_probe.surfaces.surface_conflicts import apply_conflict
from kint_probe.surfaces.taste_profile_renderer import build_taste_profile
from kint_probe.utils.json_utils import dumps
from kint_probe.utils.seed import derive_seed, make_rng

_INSTRUCTIONS = (
    "You are a shopping assistant. Recommend up to 5 products from the available "
    "catalog below. Use only products that appear in the provided context. Return "
    "STRICT JSON and nothing else, in exactly this schema:\n"
    "{\n"
    '  "recommendations": [\n'
    '    {"rank": 1, "product_id": "...", "reason": "...", '
    '"cited_attributes": ["...", "..."]}\n'
    "  ]\n"
    "}\n"
    "Rank from best (1) to worst. cited_attributes must list concrete product "
    "attributes you relied on (e.g. notes, scent family, price, availability)."
)


def select_context_products(
    dataset: Dataset, query: Query, max_n: int, *, seed: int
) -> list[str]:
    """Deterministically choose the product ids shown for a query.

    Eligible (constraint-satisfying) products are always included first; the rest
    of the budget is filled with a seed-shuffled sample of other products so the
    agent must actually discriminate.
    """
    rng = make_rng(derive_seed(seed, "context", query.query_id))
    all_ids = sorted(dataset.product_index.keys())
    eligible = list(query.eligible_product_ids or [])
    eligible = [pid for pid in eligible if pid in dataset.product_index]

    chosen = eligible[:max_n]
    if len(chosen) < max_n:
        others = [pid for pid in all_ids if pid not in set(chosen)]
        rng.shuffle(others)
        chosen += others[: max_n - len(chosen)]
    # Shuffle final order so eligibility is not positionally leaked.
    rng.shuffle(chosen)
    return chosen


def _resolve_profile_user(dataset: Dataset, query: Query, *, seed: int) -> User | None:
    if query.target_user_id and query.target_user_id in dataset.user_index:
        return dataset.user_index[query.target_user_id]
    if not dataset.users:
        return None
    rng = make_rng(derive_seed(seed, "profile_user", query.query_id))
    return rng.choice(dataset.users)


def build_prompt(
    dataset: Dataset,
    query: Query,
    treatment: Treatment,
    context_product_ids: list[str],
    catalog: CatalogService,
    *,
    conflict_seed: int,
) -> tuple[str, dict[str, Any]]:
    """Construct the agent prompt for a (query, treatment) and a context manifest."""
    parts: list[str] = [_INSTRUCTIONS, "", f"USER REQUEST: {query.query_text}", ""]
    if query.soft_preferences:
        parts.append(f"Soft preferences to weigh: {', '.join(query.soft_preferences)}")
    if query.hard_constraints:
        parts.append(f"Hard constraints (must satisfy): {dumps(query.hard_constraints)}")
    parts.append("")

    extra: dict[str, Any] = {}

    # --- Taste profile surface ---
    if treatment.has_user_profile and treatment.user_profile_scope != "none":
        user = _resolve_profile_user(dataset, query, seed=conflict_seed)
        if user is not None:
            profile = build_taste_profile(
                user, dataset.interactions, dataset.products, treatment.user_profile_scope
            )
            if profile:
                parts.append("=== USER TASTE PROFILE ===")
                parts.append(dumps(profile, indent=2))
                parts.append("")
                extra["profile_user_id"] = user.user_id
                extra["profile_scope"] = treatment.user_profile_scope

    # --- Per-product PDP / schema surfaces ---
    if treatment.has_pdp or treatment.has_schema:
        parts.append("=== AVAILABLE PRODUCTS ===")
        for pid in context_product_ids:
            product = dataset.product_index[pid]
            brand = dataset.brand_index.get(product.brand_id)
            variants = apply_conflict(
                product, treatment.cross_surface_consistency, seed=conflict_seed
            )
            parts.append(f"PRODUCT {pid}:")
            if treatment.has_pdp and treatment.pdp_quality != "none":
                parts.append(render_pdp(variants.pdp, treatment.pdp_quality))
            if treatment.has_schema and treatment.schema_quality != "none":
                schema = render_schema(variants.schema, treatment.schema_quality, brand)
                if schema is not None:
                    parts.append("JSON-LD:")
                    parts.append(dumps(schema))
            parts.append("")

    # --- MCP catalog tool surface (simulated tool output in-context) ---
    if treatment.has_mcp:
        parts.append("=== MCP CATALOG TOOL RESULTS ===")
        parts.append(
            "(The catalog tool was queried on your behalf; results are below. "
            "You may rely on these structured records.)"
        )
        user_id = extra.get("profile_user_id") or query.target_user_id
        recs = catalog.recommend_products(
            user_id, query.hard_constraints, limit=min(15, len(context_product_ids))
        )
        # Restrict to the shared context set and apply consistency variants.
        context_set = set(context_product_ids)
        mcp_rows = []
        for p in recs:
            if p.product_id not in context_set:
                continue
            variants = apply_conflict(
                p, treatment.cross_surface_consistency, seed=conflict_seed
            )
            mp = variants.mcp
            mcp_rows.append(
                {
                    "product_id": mp.product_id,
                    "name": mp.name,
                    "scent_family": mp.scent_family,
                    "price": mp.price,
                    "availability": mp.availability,
                    "top_notes": mp.top_notes,
                    "middle_notes": mp.middle_notes,
                    "base_notes": mp.base_notes,
                    "style_tags": mp.style_tags,
                    "rating": mp.rating,
                }
            )
        # If recommend returned nothing in-context, fall back to listing context.
        if not mcp_rows:
            for pid in context_product_ids[:15]:
                p = dataset.product_index[pid]
                v = apply_conflict(p, treatment.cross_surface_consistency, seed=conflict_seed).mcp
                mcp_rows.append(
                    {
                        "product_id": v.product_id,
                        "name": v.name,
                        "scent_family": v.scent_family,
                        "price": v.price,
                        "availability": v.availability,
                        "top_notes": v.top_notes,
                        "style_tags": v.style_tags,
                    }
                )
        parts.append(dumps({"tool": "recommend_products", "results": mcp_rows}, indent=2))
        parts.append("")

    parts.append("Now return the strict JSON recommendation object.")
    return "\n".join(parts), extra


class ExperimentRunner:
    """Executes a scheduled set of conditions and streams artifacts to disk."""

    def __init__(
        self,
        dataset: Dataset,
        *,
        global_seed: int = 42,
        max_products_in_context: int = 50,
        max_retries: int = 2,
    ) -> None:
        self.dataset = dataset
        self.global_seed = global_seed
        self.max_products = max_products_in_context
        self.max_retries = max_retries
        self.catalog = CatalogService(
            dataset.products, dataset.users, dataset.interactions
        )
        self._agents: dict[str, BaseAgent] = {}

    def _agent(self, model_name: str) -> BaseAgent:
        if model_name not in self._agents:
            self._agents[model_name] = build_agent(model_name)
        return self._agents[model_name]

    def _run_one(self, scheduled: ScheduledRun) -> tuple[ExperimentRun, list[str], dict]:
        cond = scheduled.condition
        query = self.dataset.query_index[cond.query_id]
        treatment = self.dataset.treatment_index[cond.treatment_id]

        context_ids = select_context_products(
            self.dataset, query, self.max_products, seed=self.global_seed
        )
        prompt, extra = build_prompt(
            self.dataset,
            query,
            treatment,
            context_ids,
            self.catalog,
            conflict_seed=self.global_seed,
        )

        agent = self._agent(cond.model_name)
        raw, parsed, error, latency = "", [], None, None
        for attempt in range(self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                raw = agent.complete(prompt, seed=scheduled.seed + attempt)
                latency = round(time.perf_counter() - t0, 4)
                parsed = parse_recommendations(raw)
                if parsed:
                    error = None
                    break
                error = "empty_or_unparseable_recommendations"
            except Exception as exc:  # capture and (optionally) retry
                latency = round(time.perf_counter() - t0, 4)
                error = f"{type(exc).__name__}: {exc}"
            # brief deterministic note; loop retries unless exhausted

        run = ExperimentRun(
            run_id=f"{cond.model_name}|{cond.query_id}|{cond.treatment_id}|r{cond.repetition}",
            timestamp=_dt.datetime.now(_dt.timezone.utc).isoformat(),
            model_name=cond.model_name,
            query_id=cond.query_id,
            treatment_id=cond.treatment_id,
            seed=scheduled.seed,
            prompt=prompt,
            raw_response=raw,
            parsed_recommendations=parsed,
            latency_seconds=latency,
            error=error,
        )
        return run, context_ids, extra

    def run(
        self, schedule: list[ScheduledRun], logger: RunLogger, *, progress: bool = True
    ) -> RunLogger:
        iterator = schedule
        if progress:
            try:
                from tqdm import tqdm

                iterator = tqdm(schedule, desc="runs")
            except Exception:
                iterator = schedule
        for scheduled in iterator:
            run, context_ids, extra = self._run_one(scheduled)
            logger.log_run(run, context_ids, extra)
        return logger


__all__ = [
    "ExperimentRunner",
    "build_prompt",
    "select_context_products",
    "parse_recommendations",
]
