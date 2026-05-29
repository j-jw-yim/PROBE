"""Run-batch logging: artifacts written under data/runs/<batch_id>/.

Artifacts
---------
  raw_responses.jsonl     : one ExperimentRun per unit (prompt + raw + parsed).
  parsed_responses.jsonl  : compact {run_id, parsed_recommendations} per unit.
  context.jsonl           : per-unit context manifest (product ids in context),
                            used by the evaluator to reconstruct exposed surfaces.
  manifest.json           : batch metadata (config, schedule diagnostics, counts).
"""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path
from typing import Any

from kint_probe.schemas import ExperimentRun
from kint_probe.utils.hashing import stable_hash
from kint_probe.utils.io import PATHS, append_jsonl, ensure_dir


def new_batch_id() -> str:
    """Timestamped batch id that sorts lexically by time (UTC)."""
    ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    salt = stable_hash(ts, _dt.datetime.now().microsecond)[:6]
    return f"{ts}_{salt}"


def resolve_batch_id(run_id: str | None, latest: bool = False) -> str:
    """Resolve a user-facing run id, supporting 'latest'/None => newest batch."""
    if run_id and run_id != "latest" and not latest:
        return run_id
    runs_dir = PATHS.runs
    candidates = sorted(
        [p.name for p in runs_dir.glob("*") if p.is_dir()],
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(
            f"No run batches found under {runs_dir}. Run an experiment first."
        )
    return candidates[0]


class RunLogger:
    """Streams run artifacts to disk as the experiment progresses."""

    def __init__(self, batch_id: str | None = None) -> None:
        self.batch_id = batch_id or new_batch_id()
        self.dir = ensure_dir(PATHS.run_dir(self.batch_id))
        self.raw_path = self.dir / "raw_responses.jsonl"
        self.parsed_path = self.dir / "parsed_responses.jsonl"
        self.context_path = self.dir / "context.jsonl"
        self.manifest_path = self.dir / "manifest.json"
        self._count = 0

    def log_run(
        self,
        run: ExperimentRun,
        context_product_ids: list[str],
        context_extra: dict[str, Any] | None = None,
    ) -> None:
        append_jsonl(self.raw_path, run)
        append_jsonl(
            self.parsed_path,
            {"run_id": run.run_id, "parsed_recommendations": run.parsed_recommendations},
        )
        record = {
            "run_id": run.run_id,
            "query_id": run.query_id,
            "treatment_id": run.treatment_id,
            "model_name": run.model_name,
            "context_product_ids": context_product_ids,
        }
        if context_extra:
            record.update(context_extra)
        append_jsonl(self.context_path, record)
        self._count += 1

    def write_manifest(self, meta: dict[str, Any]) -> Path:
        meta = {**meta, "batch_id": self.batch_id, "n_runs": self._count}
        self.manifest_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return self.manifest_path


__all__ = ["RunLogger", "new_batch_id", "resolve_batch_id"]
