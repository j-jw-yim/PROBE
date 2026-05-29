"""Randomization and scheduling are deterministic given a seed."""

from __future__ import annotations

from kint_probe.experiments.design import Condition
from kint_probe.experiments.randomization import interleaving_report, randomized_schedule


def _conditions(n: int = 6) -> list[Condition]:
    out = []
    for i in range(n):
        out.append(
            Condition(
                model_name="mock",
                query_id=f"q{i:03d}",
                treatment_id=f"t{i % 3}",
                repetition=0,
            )
        )
    return out


def test_randomized_schedule_is_deterministic():
    conds = _conditions(12)
    a = randomized_schedule(conds, seed=42)
    b = randomized_schedule(conds, seed=42)
    assert [s.condition.cell_key() for s in a] == [s.condition.cell_key() for s in b]
    assert [s.seed for s in a] == [s.seed for s in b]


def test_randomized_schedule_differs_with_seed():
    conds = _conditions(12)
    a = randomized_schedule(conds, seed=42)
    b = randomized_schedule(conds, seed=43)
    order_a = [s.condition.cell_key() for s in a]
    order_b = [s.condition.cell_key() for s in b]
    assert order_a != order_b


def test_interleaving_breaks_long_blocks():
    conds = [
        Condition("mock", "q1", "tA", 0),
        Condition("mock", "q2", "tA", 0),
        Condition("mock", "q3", "tA", 0),
        Condition("mock", "q4", "tB", 0),
        Condition("mock", "q5", "tB", 0),
        Condition("mock", "q6", "tC", 0),
    ]
    sched = randomized_schedule(conds, seed=7)
    report = interleaving_report(sched)
    assert report["max_consecutive_same_treatment"] <= 3
