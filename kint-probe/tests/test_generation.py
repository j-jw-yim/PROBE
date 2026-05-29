"""Synthetic catalog generation validates against the fragrance ontology."""

from __future__ import annotations

from kint_probe.generation import (
    generate_brands,
    generate_products,
    generate_users,
)
from kint_probe.ontology.validators import validate_catalog, validate_product_vocab
from kint_probe.schemas import Product


def test_products_validate_against_ontology():
    brands = generate_brands(5, seed=7)
    products = generate_products(brands, 40, seed=7)
    report = validate_catalog(products, coherent=True)
    assert report.ok, report.errors[:5]

    for p in products:
        vocab = validate_product_vocab(p)
        assert vocab.ok, vocab.errors


def test_products_are_internally_coherent():
    brands = generate_brands(3, seed=11)
    products = generate_products(brands, 20, seed=11)
    for p in products:
        assert isinstance(p, Product)
        assert p.price > 0
        assert len(p.top_notes) >= 1
        assert p.scent_family in {
            "woody",
            "floral",
            "amber",
            "fresh",
            "citrus",
            "aromatic",
            "gourmand",
            "musky",
            "spicy",
            "green",
            "aquatic",
            "fruity",
            "smoky",
        }
