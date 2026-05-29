"""Surface ablations: isolate the contribution of each surface.

These are descriptive contrasts (not causal claims) computed by comparing the
named treatments that toggle one surface at a time. They complement the
regression coefficients with interpretable mean differences + bootstrap CIs.
"""

from __future__ import annotations

import pandas as pd

from kint_probe.analysis.regression import bootstrap_ci

# Named contrasts: (label, treatment_A, treatment_B, outcome). The reported
# delta is mean(B) - mean(A); a positive delta means B improves the outcome.
CONTRASTS: list[tuple[str, str, str, str]] = [
    ("schema_adds_to_pdp", "T1_PDP_RICH", "T3_PDP_RICH_SCHEMA_RICH", "faithfulness"),
    ("mcp_vs_pdp_only", "T1_PDP_RICH", "T4_MCP_ONLY", "constraint_satisfaction"),
    ("full_vs_pdp", "T1_PDP_RICH", "T5_PDP_SCHEMA_MCP", "surfacing_rate"),
    (
        "price_inconsistency_hurts_faithfulness",
        "T5_PDP_SCHEMA_MCP",
        "T6_PDP_SCHEMA_MCP_INCONSISTENT_PRICE",
        "faithfulness",
    ),
    (
        "availability_inconsistency_hurts_constraints",
        "T5_PDP_SCHEMA_MCP",
        "T7_PDP_SCHEMA_MCP_INCONSISTENT_AVAILABILITY",
        "constraint_satisfaction",
    ),
    (
        "brand_local_profile_personalization",
        "T5_PDP_SCHEMA_MCP",
        "T8_PDP_SCHEMA_MCP_BRAND_LOCAL_PROFILE",
        "personalization",
    ),
    (
        "cross_brand_profile_personalization",
        "T8_PDP_SCHEMA_MCP_BRAND_LOCAL_PROFILE",
        "T9_PDP_SCHEMA_MCP_CROSS_BRAND_PROFILE",
        "personalization",
    ),
]


def _mean_ci(df: pd.DataFrame, treatment: str, outcome: str):
    sub = df[df["treatment_name"] == treatment]
    if sub.empty or outcome not in sub.columns:
        return None
    return bootstrap_ci(sub[outcome])


def run_ablations(df: pd.DataFrame) -> pd.DataFrame:
    """Compute the named single-surface contrasts with bootstrap CIs."""
    rows = []
    for label, a, b, outcome in CONTRASTS:
        ca = _mean_ci(df, a, outcome)
        cb = _mean_ci(df, b, outcome)
        if ca is None or cb is None:
            rows.append({"contrast": label, "outcome": outcome, "status": "missing_data"})
            continue
        rows.append(
            {
                "contrast": label,
                "outcome": outcome,
                "treatment_a": a,
                "treatment_b": b,
                "mean_a": ca[0],
                "mean_b": cb[0],
                "delta": cb[0] - ca[0],
                "a_ci_lo": ca[1],
                "a_ci_hi": ca[2],
                "b_ci_lo": cb[1],
                "b_ci_hi": cb[2],
                "status": "ok",
            }
        )
    return pd.DataFrame(rows)


__all__ = ["CONTRASTS", "run_ablations"]
