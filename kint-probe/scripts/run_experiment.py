"""Run the full experiment from configs/experiment.yaml.

Usage:
    python scripts/run_experiment.py [--config configs/experiment.yaml]
                                     [--models mock openai:gpt-4.1-mini]
                                     [--max-queries 200] [--reps 3]
Prints the batch id of the produced run (used by evaluate/analyze).
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import argparse

from kint_probe.datasets import load_dataset
from kint_probe.experiments.logging import RunLogger
from kint_probe.experiments.runner import ExperimentRunner
from kint_probe.experiments.scheduler import build_schedule
from kint_probe.utils.env import load_env
from kint_probe.utils.io import PATHS, read_yaml


def run_experiment(config: dict) -> str:
    dataset = load_dataset()
    if not dataset.products or not dataset.queries or not dataset.treatments:
        raise SystemExit("No generated data found. Run scripts/generate_all.py first.")

    schedule, meta = build_schedule(dataset, config)
    print(
        f"[schedule] {meta['n_conditions']} conditions "
        f"({meta['n_queries']} queries x {meta['n_treatments']} treatments x "
        f"{meta['repetitions_per_condition']} reps x {len(meta['models'])} models)"
    )
    print(f"[interleaving] {meta['interleaving']}")

    runner = ExperimentRunner(
        dataset,
        global_seed=meta["seed"],
        max_products_in_context=meta["max_products_in_context"],
    )
    logger = RunLogger()
    runner.run(schedule, logger)
    logger.write_manifest({"config": config, "schedule_meta": meta})
    print(f"[done] batch_id={logger.batch_id}")
    print(f"[artifacts] {logger.dir}")
    return logger.batch_id


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(description="Run a Kint-PROBE experiment.")
    parser.add_argument("--config", default=str(PATHS.configs / "experiment.yaml"))
    parser.add_argument("--models", nargs="*", default=None)
    parser.add_argument("--max-queries", type=int, default=None)
    parser.add_argument("--reps", type=int, default=None)
    parser.add_argument("--treatments", nargs="*", default=None)
    args = parser.parse_args()

    config = read_yaml(args.config)
    if args.models is not None:
        config["models"] = args.models
    if args.max_queries is not None:
        config["max_queries"] = args.max_queries
    if args.reps is not None:
        config["repetitions_per_condition"] = args.reps
    if args.treatments is not None:
        config["treatments"] = args.treatments

    run_experiment(config)


if __name__ == "__main__":
    main()
