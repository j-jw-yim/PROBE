"""Deterministic MockAgent.

The MockAgent lets the entire pipeline run end-to-end with no API keys. It is not
a language model: it reads the product ids and ontology tokens present in the
prompt and produces a strict-JSON recommendation list deterministically.

Behavior (intentionally simple and auditable):
  * Find product ids (``prod_xxxxxxxx``) in the prompt, in order of appearance.
  * For each candidate, count ontology tokens (notes/families/styles) that appear
    in the prompt text near that id; richer context => higher score.
  * Rank by score (desc), tie-broken by a seed-derived permutation so repetitions
    differ slightly, then emit up to 5 with grounded ``cited_attributes``.

This yields realistic-looking, faithfully-grounded output whose quality varies
with how much information the treatment exposed -- useful for exercising every
evaluator and analysis path.
"""

from __future__ import annotations

import re
from typing import Any

from kint_probe.agents.base_agent import BaseAgent
from kint_probe.ontology import fragrance_ontology as fo
from kint_probe.utils.json_utils import dumps
from kint_probe.utils.seed import make_rng

_PRODUCT_RE = re.compile(r"prod_[0-9a-f]{6,}")
_VOCAB = sorted(set(fo.NOTES) | set(fo.SCENT_FAMILIES) | set(fo.STYLE_TAGS), key=len, reverse=True)


class MockAgent(BaseAgent):
    name = "mock"

    def __init__(self, model: str = "mock-deterministic-v1", **kwargs: Any) -> None:
        super().__init__(model=model, **kwargs)

    def _candidate_blocks(self, prompt: str) -> list[tuple[str, str]]:
        """Return (product_id, nearby_text) blocks in order of first appearance."""
        blocks: list[tuple[str, str]] = []
        seen: set[str] = set()
        for m in _PRODUCT_RE.finditer(prompt):
            pid = m.group(0)
            if pid in seen:
                continue
            seen.add(pid)
            # A window of context around the id approximates the product block.
            start = max(0, m.start() - 40)
            end = min(len(prompt), m.end() + 400)
            blocks.append((pid, prompt[start:end].lower()))
        return blocks

    def _cited(self, text: str, limit: int = 4) -> list[str]:
        cited: list[str] = []
        for token in _VOCAB:
            if token in text and token not in cited:
                cited.append(token)
            if len(cited) >= limit:
                break
        return cited

    def complete(
        self,
        prompt: str,
        tools: list[dict[str, Any]] | None = None,
        seed: int | None = None,
    ) -> str:
        rng = make_rng(seed if seed is not None else 0)
        blocks = self._candidate_blocks(prompt)
        if not blocks:
            return dumps({"recommendations": []})

        scored = []
        for pid, text in blocks:
            cited = self._cited(text)
            # Score = grounded-attribute richness + tiny deterministic jitter.
            score = len(cited) + rng.random() * 0.5
            scored.append((score, pid, cited))
        scored.sort(key=lambda x: (-x[0], x[1]))

        recs = []
        for rank, (_, pid, cited) in enumerate(scored[:5], start=1):
            reason_bits = ", ".join(cited) if cited else "matches the request"
            recs.append(
                {
                    "rank": rank,
                    "product_id": pid,
                    "reason": f"Recommended because it features {reason_bits}.",
                    "cited_attributes": cited,
                }
            )
        return dumps({"recommendations": recs})


__all__ = ["MockAgent"]
