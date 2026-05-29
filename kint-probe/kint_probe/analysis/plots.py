"""Publication-ready matplotlib figures (matplotlib only, no seaborn).

Each function writes a PNG and returns its path. All are defensive against empty
or NaN-heavy frames so they no-op cleanly on tiny pilots.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless backend for scripts/CI
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from kint_probe.analysis.regression import grouped_bootstrap  # noqa: E402
from kint_probe.utils.io import PATHS, ensure_dir  # noqa: E402


def _outdir(out_dir: Path | str | None) -> Path:
    return ensure_dir(Path(out_dir) if out_dir else PATHS.figures)


def _save(fig, path: Path) -> Path:
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _bar_with_ci(df, group_col, value_col, title, ylabel, path) -> Path | None:
    if df.empty or value_col not in df.columns:
        return None
    stats = grouped_bootstrap(df.dropna(subset=[value_col]), group_col, value_col)
    if stats.empty:
        return None
    fig, ax = plt.subplots(figsize=(max(6, 0.7 * len(stats)), 4))
    x = np.arange(len(stats))
    err = np.vstack(
        [stats["mean"] - stats["ci_lo"], stats["ci_hi"] - stats["mean"]]
    )
    ax.bar(x, stats["mean"], yerr=err, capsize=4, color="#4C72B0")
    ax.set_xticks(x)
    ax.set_xticklabels(stats[group_col], rotation=45, ha="right")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, path)


def plot_surfacing_rate_by_treatment(df, out_dir=None) -> Path | None:
    return _bar_with_ci(
        df, "treatment_name", "surfacing_rate",
        "Surfacing rate by treatment", "mean surfacing rate",
        _outdir(out_dir) / "surfacing_rate_by_treatment.png",
    )


def plot_rank_by_treatment(df, out_dir=None) -> Path | None:
    col = "first_eligible_rank"
    if df.empty or col not in df.columns:
        return None
    sub = df.dropna(subset=[col])
    if sub.empty:
        return None
    stats = grouped_bootstrap(sub, "treatment_name", col)
    fig, ax = plt.subplots(figsize=(max(6, 0.7 * len(stats)), 4))
    x = np.arange(len(stats))
    err = np.vstack([stats["mean"] - stats["ci_lo"], stats["ci_hi"] - stats["mean"]])
    ax.errorbar(x, stats["mean"], yerr=err, fmt="o", capsize=4, color="#C44E52")
    ax.set_xticks(x)
    ax.set_xticklabels(stats["treatment_name"], rotation=45, ha="right")
    ax.set_ylabel("mean first-eligible rank (lower=better)")
    ax.set_title("Rank of first eligible product by treatment")
    ax.invert_yaxis()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, _outdir(out_dir) / "rank_by_treatment.png")


def plot_constraint_satisfaction_by_treatment(df, out_dir=None) -> Path | None:
    return _bar_with_ci(
        df, "treatment_name", "constraint_satisfaction",
        "Constraint satisfaction by treatment", "mean constraint satisfaction",
        _outdir(out_dir) / "constraint_satisfaction_by_treatment.png",
    )


def plot_faithfulness_by_treatment(df, out_dir=None) -> Path | None:
    return _bar_with_ci(
        df, "treatment_name", "faithfulness",
        "Faithfulness by treatment", "mean faithfulness",
        _outdir(out_dir) / "faithfulness_by_treatment.png",
    )


def plot_personalization_lift(df, out_dir=None) -> Path | None:
    return _bar_with_ci(
        df, "user_profile_scope", "personalization",
        "Personalization by profile scope", "mean personalization",
        _outdir(out_dir) / "personalization_lift.png",
    )


def plot_model_treatment_heatmap(df, value_col="faithfulness", out_dir=None) -> Path | None:
    if df.empty or value_col not in df.columns:
        return None
    pivot = df.pivot_table(
        index="model_name", columns="treatment_name", values=value_col, aggfunc="mean"
    )
    if pivot.empty:
        return None
    fig, ax = plt.subplots(figsize=(max(6, 0.7 * pivot.shape[1]), max(3, 0.6 * pivot.shape[0])))
    im = ax.imshow(pivot.values, aspect="auto", cmap="viridis")
    ax.set_xticks(np.arange(pivot.shape[1]))
    ax.set_xticklabels(pivot.columns, rotation=45, ha="right")
    ax.set_yticks(np.arange(pivot.shape[0]))
    ax.set_yticklabels(pivot.index)
    ax.set_title(f"Model x treatment: mean {value_col}")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    return _save(fig, _outdir(out_dir) / f"model_treatment_heatmap_{value_col}.png")


def plot_all(df, out_dir=None) -> list[Path]:
    out = _outdir(out_dir)
    fns = [
        plot_surfacing_rate_by_treatment,
        plot_rank_by_treatment,
        plot_constraint_satisfaction_by_treatment,
        plot_faithfulness_by_treatment,
        plot_personalization_lift,
        plot_model_treatment_heatmap,
    ]
    paths = []
    for fn in fns:
        p = fn(df, out_dir=out)
        if p is not None:
            paths.append(p)
    return paths


__all__ = [
    "plot_surfacing_rate_by_treatment",
    "plot_rank_by_treatment",
    "plot_constraint_satisfaction_by_treatment",
    "plot_faithfulness_by_treatment",
    "plot_personalization_lift",
    "plot_model_treatment_heatmap",
    "plot_all",
]
