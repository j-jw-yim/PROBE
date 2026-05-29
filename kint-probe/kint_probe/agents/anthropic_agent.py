"""Anthropic-backed agent adapter (placeholder, lazily importing the SDK).

Implements ``complete`` against the Messages API. Provided as a working skeleton;
verify the model id and SDK version before relying on it for a paper run.
"""

from __future__ import annotations

from typing import Any

from kint_probe.agents.base_agent import BaseAgent
from kint_probe.utils.env import require_env


class AnthropicAgent(BaseAgent):
    name = "anthropic"

    def __init__(
        self,
        model: str = "claude-3-5-sonnet-latest",
        api_key_env: str = "ANTHROPIC_API_KEY",
        temperature: float = 0.0,
        max_tokens: int = 1024,
        **kwargs: Any,
    ) -> None:
        super().__init__(model=model, **kwargs)
        self.api_key_env = api_key_env
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client = None

    def _ensure_client(self):
        if self._client is None:
            try:
                import anthropic
            except Exception as exc:  # pragma: no cover - optional dep
                raise RuntimeError(
                    "anthropic package not installed. Run: pip install '.[api]'"
                ) from exc
            self._client = anthropic.Anthropic(api_key=require_env(self.api_key_env))
        return self._client

    def complete(
        self,
        prompt: str,
        tools: list[dict[str, Any]] | None = None,
        seed: int | None = None,
    ) -> str:
        client = self._ensure_client()
        msg = client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        # Concatenate text blocks.
        return "".join(
            block.text for block in msg.content if getattr(block, "type", "") == "text"
        )


__all__ = ["AnthropicAgent"]
