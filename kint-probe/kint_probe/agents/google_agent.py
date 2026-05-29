"""Google Gemini-backed agent adapter (placeholder, lazily importing the SDK)."""

from __future__ import annotations

from typing import Any

from kint_probe.agents.base_agent import BaseAgent
from kint_probe.utils.env import require_env


class GoogleAgent(BaseAgent):
    name = "google"

    def __init__(
        self,
        model: str = "gemini-1.5-pro",
        api_key_env: str = "GOOGLE_API_KEY",
        temperature: float = 0.0,
        max_tokens: int = 1024,
        **kwargs: Any,
    ) -> None:
        super().__init__(model=model, **kwargs)
        self.api_key_env = api_key_env
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._model = None

    def _ensure_model(self):
        if self._model is None:
            try:
                import google.generativeai as genai
            except Exception as exc:  # pragma: no cover - optional dep
                raise RuntimeError(
                    "google-generativeai not installed. Run: pip install '.[api]'"
                ) from exc
            genai.configure(api_key=require_env(self.api_key_env))
            self._model = genai.GenerativeModel(self.model)
        return self._model

    def complete(
        self,
        prompt: str,
        tools: list[dict[str, Any]] | None = None,
        seed: int | None = None,
    ) -> str:
        model = self._ensure_model()
        resp = model.generate_content(
            prompt,
            generation_config={
                "temperature": self.temperature,
                "max_output_tokens": self.max_tokens,
            },
        )
        return getattr(resp, "text", "") or ""


__all__ = ["GoogleAgent"]
