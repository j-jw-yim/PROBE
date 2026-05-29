"""Optional LLM-as-judge wrapper.

Wraps any BaseAgent to produce rubric scores for a run. This is OPTIONAL and not
required for the main results; deterministic evaluators are authoritative. The
judge is useful as a robustness cross-check on a sampled subset of runs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from kint_probe.agents.base_agent import BaseAgent
from kint_probe.evaluation.rubric import RUBRIC_CRITERIA, build_judge_prompt
from kint_probe.utils.json_utils import dumps, extract_json


@dataclass
class JudgeResult:
    scores: dict[str, float] = field(default_factory=dict)
    rationale: str = ""
    raw: str = ""


class LLMJudge:
    def __init__(self, agent: BaseAgent) -> None:
        self.agent = agent

    def judge(self, context: str, recommendations: list[dict[str, Any]]) -> JudgeResult:
        prompt = build_judge_prompt(context, dumps({"recommendations": recommendations}))
        raw = self.agent.complete(prompt)
        obj = extract_json(raw) or {}
        scores = {}
        for crit in RUBRIC_CRITERIA:
            try:
                scores[crit] = float(obj.get(crit))
            except (TypeError, ValueError):
                scores[crit] = float("nan")
        return JudgeResult(scores=scores, rationale=str(obj.get("rationale", "")), raw=raw)


__all__ = ["LLMJudge", "JudgeResult"]
