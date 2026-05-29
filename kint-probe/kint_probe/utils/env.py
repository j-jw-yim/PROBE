"""Environment + .env loading helpers."""

from __future__ import annotations

import os
from pathlib import Path

from kint_probe.utils.io import REPO_ROOT


def load_env(dotenv_path: Path | str | None = None) -> None:
    """Load variables from a .env file if python-dotenv is available.

    Silently no-ops when the package or file is missing so the pipeline still
    runs with the MockAgent and no configuration at all.
    """
    path = Path(dotenv_path) if dotenv_path else REPO_ROOT / ".env"
    try:
        from dotenv import load_dotenv
    except Exception:  # pragma: no cover - optional dependency
        return
    if path.exists():
        load_dotenv(path)


def get_env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


def require_env(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise RuntimeError(
            f"Missing required environment variable {name!r}. "
            "Copy .env.example to .env and fill it in, or use the 'mock' model."
        )
    return val


__all__ = ["load_env", "get_env", "require_env"]
