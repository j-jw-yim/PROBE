"""Treatment configs expose the expected surfaces in prompts."""

from __future__ import annotations

from kint_probe.experiments.runner import build_prompt, select_context_products
from kint_probe.generation.generate_treatments import generate_treatments
from kint_probe.surfaces.mcp_catalog_server import CatalogService


def test_named_treatments_exist():
    treatments = generate_treatments(seed=42)
    names = {t.name for t in treatments}
    expected = {
        "T0_PDP_SPARSE",
        "T1_PDP_RICH",
        "T2_PDP_RICH_SCHEMA_BASIC",
        "T3_PDP_RICH_SCHEMA_RICH",
        "T4_MCP_ONLY",
        "T5_PDP_SCHEMA_MCP",
        "T6_PDP_SCHEMA_MCP_INCONSISTENT_PRICE",
        "T7_PDP_SCHEMA_MCP_INCONSISTENT_AVAILABILITY",
        "T8_PDP_SCHEMA_MCP_BRAND_LOCAL_PROFILE",
        "T9_PDP_SCHEMA_MCP_CROSS_BRAND_PROFILE",
    }
    assert expected <= names


def test_treatment_surfaces_in_prompt(mini_dataset):
    ds = mini_dataset
    query = ds.queries[0]
    context_ids = select_context_products(ds, query, 10, seed=42)
    catalog = CatalogService(ds.products, ds.users, ds.interactions)

    t_sparse = ds.treatment_by_name["T0_PDP_SPARSE"]
    prompt_sparse, _ = build_prompt(
        ds, query, t_sparse, context_ids, catalog, conflict_seed=42
    )
    assert "AVAILABLE PRODUCTS" in prompt_sparse
    assert "JSON-LD" not in prompt_sparse
    assert "MCP CATALOG" not in prompt_sparse

    t_mcp = ds.treatment_by_name["T4_MCP_ONLY"]
    prompt_mcp, _ = build_prompt(ds, query, t_mcp, context_ids, catalog, conflict_seed=42)
    assert "MCP CATALOG TOOL RESULTS" in prompt_mcp
    assert "AVAILABLE PRODUCTS" not in prompt_mcp

    t_profile = ds.treatment_by_name["T9_PDP_SCHEMA_MCP_CROSS_BRAND_PROFILE"]
    prompt_prof, extra = build_prompt(
        ds, query, t_profile, context_ids, catalog, conflict_seed=42
    )
    assert "USER TASTE PROFILE" in prompt_prof
    assert extra.get("profile_scope") == "cross_brand"
