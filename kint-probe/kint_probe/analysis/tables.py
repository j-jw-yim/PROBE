"""Aggregation tables for results and paper export.

All tables return tidy pandas DataFrames. ``export_tables`` writes the paper CSVs.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from kint_probe.utils.io import PATHS, ensure_dir

_OUTCOMES = [
    "surfaced_any",
    "surfacing_rate",
    "constraint_satisfaction",
    "personalization",
    "faithfulness",
    "hallucinated_any",
    "first_eligible_rank",
]


def _mean_ignore_nan(s: pd.Series) -> float:
    if len(s) == 0:
        return float("nan")
    vals = s.astype(float)
    if vals.notna().sum() == 0:
        return float("nan")
    with np.errstate(all="ignore"):
        return float(np.nanmean(vals))


def summary_by(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Mean of each outcome by a grouping column (+ run counts)."""
    if df.empty:
        return pd.DataFrame()
    available = [c for c in _OUTCOMES if c in df.columns]
    agg = (
        df.groupby(group_col)[available]
        .agg(_mean_ignore_nan)
        .reset_index()
    )
    counts = df.groupby(group_col).size().reset_index(name="n_runs")
    return agg.merge(counts, on=group_col)


def treatment_summary(df: pd.DataFrame) -> pd.DataFrame:
    return summary_by(df, "treatment_name")


def model_treatment_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Model x treatment cell means for a key outcome set (long format)."""
    if df.empty:
        return pd.DataFrame()
    available = [c for c in _OUTCOMES if c in df.columns]
    return (
        df.groupby(["model_name", "treatment_name"])[available]
        .agg(_mean_ignore_nan)
        .reset_index()
    )


def query_type_treatment_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    available = [c for c in _OUTCOMES if c in df.columns]
    return (
        df.groupby(["query_type", "treatment_name"])[available]
        .agg(_mean_ignore_nan)
        .reset_index()
    )


def personalization_lift(df: pd.DataFrame) -> pd.DataFrame:
    """Personalization by profile scope (none vs brand_local vs cross_brand)."""
    if df.empty or "user_profile_scope" not in df.columns:
        return pd.DataFrame()
    return summary_by(df, "user_profile_scope")[
        ["user_profile_scope", "personalization", "n_runs"]
    ]


def export_tables(df: pd.DataFrame, out_dir: Path | str | None = None) -> list[Path]:
    """Write the standard paper CSV tables and return their paths."""
    out = ensure_dir(Path(out_dir) if out_dir else PATHS.tables)
    written: list[Path] = []
    table_builders = {
        "treatment_summary.csv": treatment_summary,
        "model_treatment_summary.csv": model_treatment_summary,
        "query_type_treatment_summary.csv": query_type_treatment_summary,
        "personalization_lift.csv": personalization_lift,
    }
    for fname, builder in table_builders.items():
        table = builder(df)
        path = out / fname
        table.to_csv(path, index=False)
        written.append(path)
    return written


__all__ = [
    "summary_by",
    "treatment_summary",
    "model_treatment_summary",
    "query_type_treatment_summary",
    "personalization_lift",
    "export_tables",
]
