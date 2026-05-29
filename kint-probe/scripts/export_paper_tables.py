"""Export paper-ready tables (CSV) for a run batch into paper/tables/.

Usage:
    python scripts/export_paper_tables.py --latest
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import argparse

from kint_probe.analysis.load_results import load_run_dataframe
from kint_probe.analysis.tables import export_tables
from kint_probe.experiments.logging import resolve_batch_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Export paper tables for a batch.")
    parser.add_argument("--run-id", default=None, help="batch id or 'latest'")
    parser.add_argument("--latest", action="store_true")
    args = parser.parse_args()

    batch_id = resolve_batch_id(args.run_id, latest=args.latest or args.run_id in (None, "latest"))
    df = load_run_dataframe(batch_id)
    if df.empty:
        raise SystemExit("No rows found; run evaluate_run.py first.")
    paths = export_tables(df)
    print(f"[export] {len(paths)} tables for batch {batch_id}:")
    for p in paths:
        print(f"  {p}")


if __name__ == "__main__":
    main()
