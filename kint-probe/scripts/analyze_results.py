"""Analyze an evaluated run batch: tables, regressions, ablations, and figures.

Usage:
    python scripts/analyze_results.py --run-id <batch_id>
    python scripts/analyze_results.py --latest
Writes:
    data/results/<batch_id>/summary_metrics.csv
    data/results/<batch_id>/regressions.json
    data/results/<batch_id>/ablations.csv
    paper/figures/*.png
    paper/tables/*.csv
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import argparse
import json

from kint_probe.analysis.ablations import run_ablations
from kint_probe.analysis.load_results import load_run_dataframe
from kint_probe.analysis.plots import plot_all
from kint_probe.analysis.regression import run_regressions
from kint_probe.analysis.tables import export_tables, treatment_summary
from kint_probe.experiments.logging import resolve_batch_id
from kint_probe.utils.io import PATHS, ensure_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a Kint-PROBE run batch.")
    parser.add_argument("--run-id", default=None, help="batch id or 'latest'")
    parser.add_argument("--latest", action="store_true")
    args = parser.parse_args()

    batch_id = resolve_batch_id(args.run_id, latest=args.latest or args.run_id in (None, "latest"))
    print(f"[analyze] batch_id={batch_id}")

    df = load_run_dataframe(batch_id)
    if df.empty:
        raise SystemExit("No rows to analyze. Did you run evaluate_run.py first?")
    print(f"[analyze] {len(df)} runs loaded across {df['treatment_name'].nunique()} treatments")

    results_dir = ensure_dir(PATHS.result_dir(batch_id))

    # Treatment-level summary -> summary_metrics.csv
    summary = treatment_summary(df)
    summary_path = results_dir / "summary_metrics.csv"
    summary.to_csv(summary_path, index=False)
    print(f"[write] {summary_path}")
    print(summary.to_string(index=False))

    # Regressions
    regs = run_regressions(df)
    reg_path = results_dir / "regressions.json"
    reg_path.write_text(json.dumps(regs, indent=2, default=str), encoding="utf-8")
    print(f"[write] {reg_path}")
    for outcome, res in regs.items():
        if "error" in res:
            print(f"  [reg] {outcome}: {res['error']}")
        else:
            print(f"  [reg] {outcome}: n={res['n']} kind={res['kind']}")

    # Ablations
    abl = run_ablations(df)
    abl_path = results_dir / "ablations.csv"
    abl.to_csv(abl_path, index=False)
    print(f"[write] {abl_path}")

    # Paper tables + figures
    tables = export_tables(df)
    print(f"[write] {len(tables)} paper tables -> {PATHS.tables}")
    figs = plot_all(df)
    print(f"[write] {len(figs)} figures -> {PATHS.figures}")
    for f in figs:
        print(f"  fig: {f.name}")


if __name__ == "__main__":
    main()
