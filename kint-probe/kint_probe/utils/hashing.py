"""Stable hashing helpers for deterministic IDs and seed derivation.

We avoid Python's builtin ``hash`` (salted per-process) so that IDs and derived
seeds are reproducible across runs and machines.
"""

from __future__ import annotations

import hashlib


def stable_hash(*parts: object) -> str:
    """Return a hex digest that is stable across processes and machines."""
    joiner = "\x1f".join(str(p) for p in parts)
    return hashlib.sha256(joiner.encode("utf-8")).hexdigest()


def stable_int(*parts: object, mod: int = 2**31 - 1) -> int:
    """Derive a stable non-negative integer (e.g. a per-cell seed) from parts."""
    digest = stable_hash(*parts)
    return int(digest[:15], 16) % mod


def short_id(prefix: str, *parts: object, length: int = 8) -> str:
    """Deterministic short id, e.g. ``prod_1a2b3c4d``."""
    return f"{prefix}_{stable_hash(*parts)[:length]}"


__all__ = ["stable_hash", "stable_int", "short_id"]
