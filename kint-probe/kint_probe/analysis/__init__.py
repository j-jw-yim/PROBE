"""Analysis: result loading, regression, plotting, ablations, and tables."""

from kint_probe.analysis.ablations import run_ablations
from kint_probe.analysis.load_results import load_run_dataframe
from kint_probe.analysis.plots import plot_all
from kint_probe.analysis.regression import bootstrap_ci, run_regressions
from kint_probe.analysis.tables import export_tables, treatment_summary

__all__ = [
    "load_run_dataframe",
    "run_regressions",
    "bootstrap_ci",
    "plot_all",
    "run_ablations",
    "treatment_summary",
    "export_tables",
]
