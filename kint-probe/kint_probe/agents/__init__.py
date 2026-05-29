"""Model-agnostic agent adapters and a config-driven factory."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kint_probe.agents.anthropic_agent import AnthropicAgent
from kint_probe.agents.base_agent import BaseAgent
from kint_probe.agents.google_agent import GoogleAgent
from kint_probe.agents.local_agent import LocalAgent
from kint_probe.agents.mock_agent import MockAgent
from kint_probe.agents.openai_agent import OpenAIAgent
from kint_probe.utils.io import PATHS, read_yaml

_PROVIDERS: dict[str, type[BaseAgent]] = {
    "mock": MockAgent,
    "openai": OpenAIAgent,
    "anthropic": AnthropicAgent,
    "google": GoogleAgent,
    "local": LocalAgent,
}


def build_agent(model_alias: str, models_config_path: Path | str | None = None) -> BaseAgent:
    """Instantiate an agent from a ``models.yaml`` alias (e.g. ``openai:gpt-4.1-mini``).

    Falls back to provider inference from the alias prefix when the alias is not
    found in the config (so ``mock`` always works with no config at all).
    """
    cfg_path = Path(models_config_path) if models_config_path else PATHS.configs / "models.yaml"
    config = read_yaml(cfg_path).get("models", {}) if cfg_path.exists() else {}
    entry: dict[str, Any] = dict(config.get(model_alias, {}))

    provider = entry.get("provider")
    if not provider:
        provider = model_alias.split(":", 1)[0] if ":" in model_alias else model_alias
    if provider not in _PROVIDERS:
        raise ValueError(
            f"Unknown provider {provider!r} for alias {model_alias!r}. "
            f"Known providers: {sorted(_PROVIDERS)}"
        )

    kwargs = {k: v for k, v in entry.items() if k != "provider"}
    if "model" not in kwargs and ":" in model_alias:
        kwargs["model"] = model_alias.split(":", 1)[1]
    return _PROVIDERS[provider](**kwargs)


__all__ = [
    "BaseAgent",
    "MockAgent",
    "OpenAIAgent",
    "AnthropicAgent",
    "GoogleAgent",
    "LocalAgent",
    "build_agent",
]
