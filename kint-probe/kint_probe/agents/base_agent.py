"""Base agent interface.

All model adapters implement ``complete``. Tool use is optional; adapters that do
not support tools should ignore the argument. Keeping the surface minimal means
the experiment runner is agnostic to the backing provider.
"""

from __future__ import annotations

import abc
from typing import Any


class BaseAgent(abc.ABC):
    """Abstract shopping-agent backend."""

    name: str = "base"

    def __init__(self, model: str = "", **kwargs: Any) -> None:
        self.model = model
        self.config = kwargs

    @abc.abstractmethod
    def complete(
        self,
        prompt: str,
        tools: list[dict[str, Any]] | None = None,
        seed: int | None = None,
    ) -> str:
        """Return the model's raw text response for ``prompt``."""
        raise NotImplementedError


__all__ = ["BaseAgent"]
