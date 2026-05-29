"""Regression models + bootstrap confidence intervals.

Fits the pre-registered models with statsmodels. Categorical predictors are
wrapped in ``C(...)``. Binary outcomes use Logit; continuous outcomes use OLS.
All fits degrade gracefully (returning an error string) when a column is missing
or has no variance -- common with the MockAgent or tiny pilots.
"""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd

try:
    import statsmodels.formula.api as smf

    _HAS_SM = True
except Exception:  # pragma: no cover - optional at import time
    _HAS_SM = False


# Pre-registered model specifications (outcome -> (formula, kind)).
MODELS: dict[str, tuple[str, str]] = {
    "surfacing": (
        "surfaced_any ~ has_mcp + has_schema + has_user_profile "
        "+ C(cross_surface_consistency) + C(query_type) + C(model_name)",
        "logit",
    ),
    "constraint_satisfaction": (
        "constraint_satisfaction ~ has_mcp + has_schema + C(query_type) + C(model_name)",
        "ols",
    ),
    "personalization": (
        "personalization ~ C(user_profile_scope) + C(query_type) + C(model_name)",
        "ols",
    ),
    "faithfulness": (
        "faithfulness ~ has_schema + has_mcp + C(cross_surface_consistency) "
        "+ C(model_name)",
        "ols",
    ),
}


def _clean_for_formula(df: pd.DataFrame, formula: str) -> pd.DataFrame:
    cols = set()
    for part in formula.replace("~", "+").split("+"):
        token = part.strip()
        if token.startswith("C(") and token.endswith(")"):
            token = token[2:-1]
        if token:
            cols.add(token)
    available = [c for c in cols if c in df.columns]
    sub = df[available].replace([np.inf, -np.inf], np.nan).dropna()
    return sub


def fit_model(df: pd.DataFrame, outcome: str) -> dict[str, Any]:
    """Fit one pre-registered model; returns params/summary or an error note."""
    if not _HAS_SM:
        return {"outcome": outcome, "error": "statsmodels not installed"}
    if outcome not in MODELS:
        return {"outcome": outcome, "error": f"unknown outcome {outcome!r}"}
    formula, kind = MODELS[outcome]
    sub = _clean_for_formula(df, formula)
    if sub.empty or len(sub) < 10:
        return {"outcome": outcome, "error": "insufficient rows after cleaning"}
    # Drop the outcome if it has no variance.
    lhs = formula.split("~")[0].strip()
    if lhs in sub and sub[lhs].nunique() < 2:
        return {"outcome": outcome, "error": f"no variance in outcome {lhs!r}"}
    try:
        if kind == "logit":
            res = smf.logit(formula, data=sub).fit(disp=False)
        else:
            res = smf.ols(formula, data=sub).fit()
    except Exception as exc:
        return {"outcome": outcome, "error": f"{type(exc).__name__}: {exc}"}
    conf = {
        str(idx): [float(row.iloc[0]), float(row.iloc[1])]
        for idx, row in res.conf_int().iterrows()
    }
    return {
        "outcome": outcome,
        "kind": kind,
        "n": int(len(sub)),
        "params": {str(k): float(v) for k, v in res.params.items()},
        "pvalues": {str(k): float(v) for k, v in res.pvalues.items()},
        "conf_int": conf,
        "summary": str(res.summary()),
    }


def run_regressions(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    return {outcome: fit_model(df, outcome) for outcome in MODELS}


def bootstrap_ci(
    values: np.ndarray | pd.Series | list[float],
    stat: Callable[[np.ndarray], float] = np.mean,
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Return (point_estimate, lo, hi) percentile bootstrap CI."""
    arr = np.asarray([v for v in values if v is not None and not (isinstance(v, float) and np.isnan(v))], dtype=float)
    if arr.size == 0:
        return (float("nan"), float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for i in range(n_boot):
        sample = rng.choice(arr, size=arr.size, replace=True)
        boots[i] = stat(sample)
    lo, hi = np.percentile(boots, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return (float(stat(arr)), float(lo), float(hi))


def grouped_bootstrap(
    df: pd.DataFrame, group_col: str, value_col: str, **kwargs
) -> pd.DataFrame:
    """Bootstrap CI of the mean of ``value_col`` within each ``group_col`` level."""
    rows = []
    for level, sub in df.groupby(group_col):
        point, lo, hi = bootstrap_ci(sub[value_col], **kwargs)
        rows.append(
            {group_col: level, "mean": point, "ci_lo": lo, "ci_hi": hi, "n": len(sub)}
        )
    return pd.DataFrame(rows).sort_values(group_col).reset_index(drop=True)


__all__ = ["MODELS", "fit_model", "run_regressions", "bootstrap_ci", "grouped_bootstrap"]
