"""Surface renderers: PDP copy, JSON-LD schema, MCP catalog, taste profiles."""

from kint_probe.surfaces.mcp_catalog_server import CatalogService, create_app
from kint_probe.surfaces.pdp_renderer import render_pdp
from kint_probe.surfaces.schema_renderer import render_schema
from kint_probe.surfaces.surface_conflicts import SurfaceVariants, apply_conflict
from kint_probe.surfaces.taste_profile_renderer import build_taste_profile

__all__ = [
    "render_pdp",
    "render_schema",
    "apply_conflict",
    "SurfaceVariants",
    "build_taste_profile",
    "CatalogService",
    "create_app",
]
