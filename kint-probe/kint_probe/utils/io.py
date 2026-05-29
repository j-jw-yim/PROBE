"""Filesystem layout and JSONL/CSV/YAML IO helpers.

All paths are resolved relative to the repository root so scripts work from any
working directory. Set KINT_PROBE_DATA_DIR to relocate the ``data/`` tree.
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator

import yaml
from pydantic import BaseModel

# repo root = two levels up from this file (kint_probe/utils/io.py -> repo).
REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    root: Path = REPO_ROOT
    configs: Path = REPO_ROOT / "configs"
    data: Path = Path(os.environ.get("KINT_PROBE_DATA_DIR", REPO_ROOT / "data"))

    @property
    def raw(self) -> Path:
        return self.data / "raw"

    @property
    def generated(self) -> Path:
        return self.data / "generated"

    @property
    def runs(self) -> Path:
        return self.data / "runs"

    @property
    def results(self) -> Path:
        return self.data / "results"

    @property
    def paper(self) -> Path:
        return self.root / "paper"

    @property
    def figures(self) -> Path:
        return self.paper / "figures"

    @property
    def tables(self) -> Path:
        return self.paper / "tables"

    def run_dir(self, run_id: str) -> Path:
        return self.runs / run_id

    def result_dir(self, run_id: str) -> Path:
        return self.results / run_id


PATHS = Paths()


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


# --- JSONL -----------------------------------------------------------------
def _to_jsonable(obj: Any) -> Any:
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    return obj


def write_jsonl(path: Path | str, records: Iterable[Any]) -> Path:
    """Write an iterable of dicts or Pydantic models to JSONL (one object/line)."""
    import json

    path = Path(path)
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(_to_jsonable(rec), ensure_ascii=False) + "\n")
    return path


def append_jsonl(path: Path | str, record: Any) -> None:
    import json

    path = Path(path)
    ensure_dir(path.parent)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(_to_jsonable(record), ensure_ascii=False) + "\n")


def read_jsonl(path: Path | str) -> Iterator[dict[str, Any]]:
    import json

    path = Path(path)
    if not path.exists():
        return
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def read_jsonl_as(path: Path | str, model: type[BaseModel]) -> list[BaseModel]:
    return [model(**rec) for rec in read_jsonl(path)]


# --- YAML ------------------------------------------------------------------
def read_yaml(path: Path | str) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


# --- CSV -------------------------------------------------------------------
def write_csv(path: Path | str, rows: list[dict[str, Any]]) -> Path:
    path = Path(path)
    ensure_dir(path.parent)
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


__all__ = [
    "PATHS",
    "Paths",
    "ensure_dir",
    "write_jsonl",
    "append_jsonl",
    "read_jsonl",
    "read_jsonl_as",
    "read_yaml",
    "write_csv",
]
