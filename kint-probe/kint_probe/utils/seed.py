"""Deterministic RNG helpers.

Centralizing RNG construction keeps every stochastic step reproducible and makes
it easy to derive independent-but-deterministic streams per experiment cell.
"""

from __future__ import annotations

import random

import numpy as np

from kint_probe.utils.hashing import stable_int


def make_rng(seed: int) -> random.Random:
    """Return a fresh ``random.Random`` seeded deterministically."""
    return random.Random(seed)


def make_np_rng(seed: int) -> np.random.Generator:
    """Return a fresh numpy Generator seeded deterministically."""
    return np.random.default_rng(seed)


def derive_seed(base_seed: int, *parts: object) -> int:
    """Derive an independent child seed from a base seed and arbitrary parts."""
    return stable_int(base_seed, *parts)


def seed_everything(seed: int) -> None:
    """Seed the global ``random`` and numpy RNGs (best-effort, for libraries)."""
    random.seed(seed)
    np.random.seed(seed % (2**32 - 1))


__all__ = ["make_rng", "make_np_rng", "derive_seed", "seed_everything"]
