"""Deterministic randomization and interleaving of experiment conditions.

Two guarantees matter for causal interpretation:
  1. Reproducibility: the same ``seed`` yields the same run order and the same
     per-condition seeds across machines/processes.
  2. Interleaving: conditions are NOT executed grouped by treatment. We shuffle
     globally so that any time/model drift is spread across treatments rather
     than confounded with a single treatment block.
"""

from __future__ import annotations

from dataclasses import dataclass

from kint_probe.experiments.design import Condition
from kint_probe.utils.seed import derive_seed, make_rng


@dataclass(frozen=True)
class ScheduledRun:
    order_index: int
    condition: Condition
    seed: int


def _max_block(order: list[Condition]) -> int:
    """Longest run of consecutive identical treatment_ids (diagnostic)."""
    longest = cur = 0
    prev = None
    for c in order:
        cur = cur + 1 if c.treatment_id == prev else 1
        prev = c.treatment_id
        longest = max(longest, cur)
    return longest


def randomized_schedule(
    conditions: list[Condition], *, seed: int
) -> list[ScheduledRun]:
    """Return a deterministically shuffled, interleaved schedule with seeds.

    Each scheduled run is assigned an independent child seed derived from the
    base seed and the condition's identity, so a given cell's seed is stable
    regardless of where it lands in the order.
    """
    rng = make_rng(derive_seed(seed, "schedule"))
    order = list(conditions)
    rng.shuffle(order)

    # Light anti-clustering pass: if the shuffle happened to place a long block
    # of the same treatment, do a couple of local swaps to break it up. This is
    # deterministic (uses the same rng) and only improves interleaving.
    for _ in range(2):
        for i in range(1, len(order)):
            if order[i].treatment_id == order[i - 1].treatment_id:
                j = rng.randrange(len(order))
                order[i], order[j] = order[j], order[i]

    scheduled: list[ScheduledRun] = []
    for idx, cond in enumerate(order):
        s = derive_seed(seed, "run", *cond.cell_key())
        scheduled.append(ScheduledRun(order_index=idx, condition=cond, seed=s))
    return scheduled


def interleaving_report(scheduled: list[ScheduledRun]) -> dict[str, int]:
    order = [s.condition for s in scheduled]
    return {
        "n_runs": len(order),
        "max_consecutive_same_treatment": _max_block(order),
        "n_treatments": len({c.treatment_id for c in order}),
        "n_models": len({c.model_name for c in order}),
    }


__all__ = ["ScheduledRun", "randomized_schedule", "interleaving_report"]
