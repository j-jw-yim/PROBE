"""Evaluate a run batch with the deterministic evaluators.

Usage:
    python scripts/evaluate_run.py --run-id <batch_id>
    python scripts/evaluate_run.py --latest
Writes:
    data/runs/<batch_id>/evaluation_results.jsonl
    data/results/<batch_id>/per_run_metrics.csv
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import argparse
import json

from kint_probe.datasets import load_dataset
from kint_probe.evaluation.metrics import evaluate_run
from kint_probe.experiments.logging import resolve_batch_id
from kint_probe.schemas import ExperimentRun
from kint_probe.utils.io import (
    PATHS,
    ensure_dir,
    read_jsonl,
    read_jsonl_as,
    write_csv,
    write_jsonl,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a Kint-PROBE run batch.")
    parser.add_argument("--run-id", default=None, help="batch id or 'latest'")
    parser.add_argument("--latest", action="store_true")
    args = parser.parse_args()

    batch_id = resolve_batch_id(args.run_id, latest=args.latest or args.run_id in (None, "latest"))
    run_dir = PATHS.run_dir(batch_id)
    print(f"[evaluate] batch_id={batch_id}")

    manifest_path = run_dir / "manifest.json"
    seed = 42
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        seed = int(manifest.get("schedule_meta", {}).get("seed", 42))

    dataset = load_dataset()
    runs = read_jsonl_as(run_dir / "raw_responses.jsonl", ExperimentRun)
    contexts = {r["run_id"]: r for r in read_jsonl(run_dir / "context.jsonl")}

    results = []
    flat_rows = []
    n_err = 0
    for run in runs:
        ctx = contexts.get(run.run_id, {})
        result = evaluate_run(run, dataset, ctx, conflict_seed=seed)
        results.append(result)
        if run.error:
            n_err += 1
        flat_rows.append(
            {
                "run_id": result.run_id,
                "model_name": run.model_name,
                "query_id": run.query_id,
                "treatment_id": run.treatment_id,
                "constraint_satisfaction": result.constraint_satisfaction_score,
                "personalization": result.personalization_score,
                "faithfulness": result.faithfulness_score,
                "n_hallucinated": len(result.hallucinated_attributes),
                "n_surfaced": len(result.surfaced_product_ids),
                "error": run.error or "",
            }
        )

    eval_path = write_jsonl(run_dir / "evaluation_results.jsonl", results)
    results_dir = ensure_dir(PATHS.result_dir(batch_id))
    csv_path = write_csv(results_dir / "per_run_metrics.csv", flat_rows)

    print(f"[evaluate] {len(results)} runs evaluated ({n_err} with run errors)")
    print(f"[write] {eval_path}")
    print(f"[write] {csv_path}")


if __name__ == "__main__":
    main()
