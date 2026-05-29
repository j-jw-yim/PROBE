"""Load run + evaluation artifacts into a tidy analysis DataFrame.

Joins ExperimentRun records, EvaluationResult records, the context manifest,
queries, and treatments into one row-per-run frame with the design factors as
columns -- the input to regression, plots, ablations, and tables.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from kint_probe.datasets import Dataset, load_dataset
from kint_probe.utils.io import PATHS, read_jsonl


def _index_jsonl(path: Path, key: str) -> dict[str, dict[str, Any]]:
    return {rec[key]: rec for rec in read_jsonl(path) if key in rec}


def _parse_notes(notes: str) -> dict[str, Any]:
    try:
        return json.loads(notes) if notes else {}
    except Exception:
        return {}


def load_run_dataframe(
    batch_id: str, dataset: Dataset | None = None
) -> pd.DataFrame:
    """Build the analysis DataFrame for a run batch."""
    dataset = dataset or load_dataset()
    run_dir = PATHS.run_dir(batch_id)

    runs = list(read_jsonl(run_dir / "raw_responses.jsonl"))
    evals = _index_jsonl(run_dir / "evaluation_results.jsonl", "run_id")
    contexts = _index_jsonl(run_dir / "context.jsonl", "run_id")

    rows: list[dict[str, Any]] = []
    for run in runs:
        rid = run["run_id"]
        ev = evals.get(rid, {})
        ctx = contexts.get(rid, {})
        treatment = dataset.treatment_index.get(run["treatment_id"])
        query = dataset.query_index.get(run["query_id"])
        notes = _parse_notes(ev.get("notes", ""))
        surf = notes.get("surfacing", {})
        reliance = ev.get("surface_reliance", {}) or {}

        row: dict[str, Any] = {
            "run_id": rid,
            "model_name": run["model_name"],
            "query_id": run["query_id"],
            "treatment_id": run["treatment_id"],
            "treatment_name": treatment.name if treatment else run["treatment_id"],
            "query_type": query.query_type if query else None,
            # design factors
            "has_pdp": int(treatment.has_pdp) if treatment else 0,
            "pdp_quality": treatment.pdp_quality if treatment else "none",
            "has_schema": int(treatment.has_schema) if treatment else 0,
            "schema_quality": treatment.schema_quality if treatment else "none",
            "has_mcp": int(treatment.has_mcp) if treatment else 0,
            "has_user_profile": int(treatment.has_user_profile) if treatment else 0,
            "user_profile_scope": treatment.user_profile_scope if treatment else "none",
            "cross_surface_consistency": (
                treatment.cross_surface_consistency if treatment else "consistent"
            ),
            # outcomes
            "constraint_satisfaction": ev.get("constraint_satisfaction_score"),
            "personalization": ev.get("personalization_score"),
            "faithfulness": ev.get("faithfulness_score"),
            "n_hallucinated": len(ev.get("hallucinated_attributes", []) or []),
            "n_citations": notes.get("n_citations"),
            # surfacing
            "surfacing_rate": surf.get("surfacing_rate"),
            "any_eligible_surfaced": surf.get("any_eligible_surfaced"),
            "first_eligible_rank": surf.get("first_eligible_rank"),
            "eligible_count": surf.get("eligible_count"),
            "n_recommended": surf.get("n_recommended"),
            # error / latency
            "error": run.get("error"),
            "latency_seconds": run.get("latency_seconds"),
        }
        # Flatten surface-reliance buckets.
        for bucket in ("pdp", "schema", "mcp", "profile", "multiple", "ungrounded"):
            row[f"reliance_{bucket}"] = reliance.get(bucket, 0.0)
        rows.append(row)

    df = pd.DataFrame(rows)
    # Convenience derived flags.
    if not df.empty:
        df["surfaced_any"] = df["any_eligible_surfaced"].apply(
            lambda v: 1 if v is True else (0 if v is False else None)
        )
        df["hallucinated_any"] = (df["n_hallucinated"] > 0).astype(int)
    return df


__all__ = ["load_run_dataframe"]
