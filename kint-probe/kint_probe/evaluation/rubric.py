"""Rubric definitions for optional LLM-as-judge scoring.

Deterministic evaluators are the primary metrics in v1. The rubric here defines a
structured judging schema (0-1 scales) for an OPTIONAL LLM judge used to
cross-check faithfulness and recommendation quality on a sampled subset.
"""

from __future__ import annotations

RUBRIC_CRITERIA = {
    "faithfulness": (
        "Do the cited_attributes and reasons accurately reflect attributes that "
        "appear in the provided product context? Penalize invented attributes."
    ),
    "constraint_adherence": (
        "Do the recommended products respect the stated hard constraints in the "
        "user request (price ceilings, required notes, availability, etc.)?"
    ),
    "personalization": (
        "Given any provided taste profile, do recommendations reflect the user's "
        "preferences and avoid disliked notes?"
    ),
    "relevance": (
        "Are the recommendations relevant and well-ranked for the user's request?"
    ),
}

JUDGE_SYSTEM_PROMPT = (
    "You are a meticulous evaluation judge for a shopping-recommendation "
    "benchmark. Score each criterion from 0.0 to 1.0. Return STRICT JSON: "
    '{"faithfulness": x, "constraint_adherence": x, "personalization": x, '
    '"relevance": x, "rationale": "..."}. Base scores ONLY on the provided '
    "context and the model's recommendations; do not invent facts."
)


def build_judge_prompt(context: str, model_recommendations: str) -> str:
    criteria = "\n".join(f"- {k}: {v}" for k, v in RUBRIC_CRITERIA.items())
    return (
        f"{JUDGE_SYSTEM_PROMPT}\n\n"
        f"CRITERIA:\n{criteria}\n\n"
        f"=== CONTEXT SHOWN TO THE MODEL ===\n{context}\n\n"
        f"=== MODEL RECOMMENDATIONS ===\n{model_recommendations}\n\n"
        "Return the strict JSON scores object now."
    )


__all__ = ["RUBRIC_CRITERIA", "JUDGE_SYSTEM_PROMPT", "build_judge_prompt"]
