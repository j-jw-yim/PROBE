"""Shared fixtures for Kint-PROBE tests."""

from __future__ import annotations

import pytest

from kint_probe.generation import (
    generate_brands,
    generate_interactions,
    generate_products,
    generate_queries,
    generate_treatments,
    generate_users,
)
from kint_probe.datasets import Dataset


@pytest.fixture(scope="module")
def mini_dataset() -> Dataset:
    """Small deterministic catalog for fast tests."""
    seed = 99
    brands = generate_brands(3, seed=seed)
    products = generate_products(brands, 12, seed=seed)
    users = generate_users(brands, 5, seed=seed)
    interactions = generate_interactions(users, products, 30, seed=seed)
    queries = generate_queries(products, users, 8, seed=seed)
    treatments = generate_treatments(seed=seed)
    return Dataset(
        brands=brands,
        products=products,
        users=users,
        interactions=interactions,
        queries=queries,
        treatments=treatments,
    )
