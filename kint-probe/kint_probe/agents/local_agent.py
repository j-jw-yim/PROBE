"""Local-model agent adapter placeholder.

Intended for an OpenAI-compatible local server (e.g. vLLM, Ollama, LM Studio).
Wire up the HTTP client of your choice in ``complete``. Left as a clearly-marked
placeholder so the registry is complete and the import never fails.
"""

from __future__ import annotations

from typing import Any

from kint_probe.agents.base_agent import BaseAgent


class LocalAgent(BaseAgent):
    name = "local"

    def __init__(self, model: str = "local-placeholder", base_url: str = "", **kwargs: Any) -> None:
        super().__init__(model=model, **kwargs)
        self.base_url = base_url

    def complete(
        self,
        prompt: str,
        tools: list[dict[str, Any]] | None = None,
        seed: int | None = None,
    ) -> str:
        raise NotImplementedError(
            "LocalAgent is a placeholder. Point base_url at an OpenAI-compatible "
            "local server and implement the HTTP call in complete()."
        )


__all__ = ["LocalAgent"]
