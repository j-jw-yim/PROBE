"""Experiment design: enumerate the factorial cells to be run.

A "condition" is a single (model, query, treatment, repetition) cell. The design
expands the configured models x queries x treatments x repetitions grid. Query
sampling is deterministic (sorted by id, then truncated to ``max_queries``).
"""

from __future__ import annotations

from dataclasses import dataclass

from kint_probe.datasets import Dataset


@dataclass(frozen=True)
class Condition:
    model_name: str
    query_id: str
    treatment_id: str
    repetition: int

    def cell_key(self) -> tuple[str, str, str, int]:
        return (self.model_name, self.query_id, self.treatment_id, self.repetition)


def select_queries(dataset: Dataset, max_queries: int) -> list[str]:
    """Deterministically select up to ``max_queries`` query ids."""
    ids = sorted(q.query_id for q in dataset.queries)
    if max_queries and max_queries > 0:
        ids = ids[:max_queries]
    return ids


def select_treatments(dataset: Dataset, names: list[str] | None) -> list[str]:
    """Select treatment ids by name; empty/None => all treatments."""
    if not names:
        return [t.treatment_id for t in dataset.treatments]
    selected = []
    for name in names:
        t = dataset.treatment_by_name.get(name)
        if t is None:
            raise ValueError(f"treatment {name!r} not found in dataset")
        selected.append(t.treatment_id)
    return selected


def enumerate_conditions(
    models: list[str],
    query_ids: list[str],
    treatment_ids: list[str],
    repetitions: int,
) -> list[Condition]:
    """Expand the full factorial grid of conditions (unshuffled)."""
    conditions: list[Condition] = []
    for model in models:
        for qid in query_ids:
            for tid in treatment_ids:
                for rep in range(repetitions):
                    conditions.append(Condition(model, qid, tid, rep))
    return conditions


__all__ = [
    "Condition",
    "select_queries",
    "select_treatments",
    "enumerate_conditions",
]
