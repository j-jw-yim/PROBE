"""Glue between configuration, experiment design, and randomization.

``build_schedule`` turns a resolved config dict + dataset into a deterministic,
interleaved list of ScheduledRun objects plus diagnostic metadata.
"""

from __future__ import annotations

from typing import Any

from kint_probe.datasets import Dataset
from kint_probe.experiments.design import (
    enumerate_conditions,
    select_queries,
    select_treatments,
)
from kint_probe.experiments.randomization import (
    ScheduledRun,
    interleaving_report,
    randomized_schedule,
)


def build_schedule(
    dataset: Dataset, config: dict[str, Any]
) -> tuple[list[ScheduledRun], dict[str, Any]]:
    """Build the full randomized schedule for an experiment config."""
    seed = int(config.get("random_seed", 42))
    models = list(config.get("models", ["mock"]))
    repetitions = int(config.get("repetitions_per_condition", 1))
    max_queries = int(config.get("max_queries", 200))
    treatment_names = config.get("treatments") or None

    query_ids = select_queries(dataset, max_queries)
    treatment_ids = select_treatments(dataset, treatment_names)
    conditions = enumerate_conditions(models, query_ids, treatment_ids, repetitions)
    schedule = randomized_schedule(conditions, seed=seed)

    meta = {
        "seed": seed,
        "models": models,
        "repetitions_per_condition": repetitions,
        "max_queries": max_queries,
        "max_products_in_context": int(config.get("max_products_in_context", 50)),
        "n_queries": len(query_ids),
        "n_treatments": len(treatment_ids),
        "n_conditions": len(conditions),
        "interleaving": interleaving_report(schedule),
    }
    return schedule, meta


__all__ = ["build_schedule"]
