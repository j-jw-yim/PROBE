"""Robust JSON extraction from LLM responses.

Models frequently wrap JSON in prose or markdown fences. ``extract_json``
tries, in order: direct parse, fenced-block parse, then balanced-brace scan.
"""

from __future__ import annotations

import json
import re
from typing import Any

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def _try_load(text: str) -> Any | None:
    try:
        return json.loads(text)
    except Exception:
        return None


def _balanced_object(text: str) -> str | None:
    """Return the first balanced ``{...}`` substring, ignoring braces in strings."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    in_str = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def extract_json(text: str) -> dict[str, Any] | None:
    """Best-effort extraction of a single JSON object from arbitrary text."""
    if not text:
        return None
    text = text.strip()

    direct = _try_load(text)
    if isinstance(direct, dict):
        return direct

    for match in _FENCE_RE.findall(text):
        loaded = _try_load(match.strip())
        if isinstance(loaded, dict):
            return loaded

    candidate = _balanced_object(text)
    if candidate:
        loaded = _try_load(candidate)
        if isinstance(loaded, dict):
            return loaded
    return None


def dumps(obj: Any, indent: int | None = None) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=indent)


__all__ = ["extract_json", "dumps"]
