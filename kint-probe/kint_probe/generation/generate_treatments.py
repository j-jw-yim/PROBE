"""Config-driven treatment generation.

Treatments are loaded from ``configs/treatments.yaml`` so new factorial cells can
be added without code changes. Each entry is validated into a Treatment schema
and assigned a deterministic ``treatment_id`` derived from its name.
"""

from __future__ import annotations

from pathlib import Path

from kint_probe.schemas import Treatment
from kint_probe.utils.hashing import short_id
from kint_probe.utils.io import PATHS, read_yaml


def generate_treatments(
    config_path: Path | str | None = None, *, seed: int = 42
) -> list[Treatment]:
    """Load and validate treatments from YAML config."""
    config_path = Path(config_path) if config_path else PATHS.configs / "treatments.yaml"
    raw = read_yaml(config_path)
    entries = raw.get("treatments", [])
    treatments: list[Treatment] = []
    for entry in entries:
        name = entry["name"]
        treatments.append(
            Treatment(
                treatment_id=short_id("treat", seed, name),
                name=name,
                has_pdp=bool(entry.get("has_pdp", False)),
                pdp_quality=str(entry.get("pdp_quality", "none")),
                has_schema=bool(entry.get("has_schema", False)),
                schema_quality=str(entry.get("schema_quality", "none")),
                has_mcp=bool(entry.get("has_mcp", False)),
                has_user_profile=bool(entry.get("has_user_profile", False)),
                user_profile_scope=str(entry.get("user_profile_scope", "none")),
                cross_surface_consistency=str(
                    entry.get("cross_surface_consistency", "consistent")
                ),
            )
        )
    return treatments


__all__ = ["generate_treatments"]
