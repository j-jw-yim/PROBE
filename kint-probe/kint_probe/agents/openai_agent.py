"""OpenAI-backed agent adapter.

Uses the official ``openai`` SDK and reads the API key from the environment. The
import is lazy so the package is only required when this adapter is actually
used; the MockAgent path needs neither the SDK nor a key.
"""

from __future__ import annotations

from typing import Any

from kint_probe.agents.base_agent import BaseAgent
from kint_probe.utils.env import require_env


class OpenAIAgent(BaseAgent):
    name = "openai"

    def __init__(
        self,
        model: str = "gpt-4.1-mini",
        api_key_env: str = "OPENAI_API_KEY",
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
                from openai import OpenAI
            except Exception as exc:  # pragma: no cover - optional dep
                raise RuntimeError(
                    "openai package not installed. Run: pip install '.[api]'"
                ) from exc
            self._client = OpenAI(api_key=require_env(self.api_key_env))
        return self._client

    def complete(
        self,
        prompt: str,
        tools: list[dict[str, Any]] | None = None,
        seed: int | None = None,
    ) -> str:
        client = self._ensure_client()
        resp = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            seed=seed,
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content or ""


__all__ = ["OpenAIAgent"]
