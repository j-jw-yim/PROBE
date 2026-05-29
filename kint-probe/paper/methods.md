# Methods — Kint-PROBE

## Overview

Kint-PROBE is a controlled factorial benchmark. We hold the synthetic product catalog and query set fixed, vary **which commerce surfaces** are exposed to the agent (PDP copy, JSON-LD, MCP catalog tool, taste profile), and measure recommendation quality with deterministic evaluators plus optional LLM judges (future work).

## Synthetic catalog

- **Domain:** fragrance MVP with controlled vocabularies (`kint_probe/ontology/fragrance_ontology.py`).
- **Generation:** seeded procedural sampling; products are internally coherent (notes, family, season, style align) unless a treatment injects cross-surface conflict.
- **Scale:** 20 brands, 300 products, 100 users, 2,000 interactions (see preregistration for exact N).
- **Hidden signals:** `ground_truth_embedding_tags` and `hidden_taste_vector_tags` are never shown to agents; used only for personalization evaluation.

## Query generation

Queries are typed: `broad`, `constraint_heavy`, `personalized`, `comparative`, `adversarial`, `cross_brand`.

Each query may include:

- `hard_constraints` — price caps, required/excluded notes, season, stock, etc. (see `constraint_satisfaction.py`)
- `soft_preferences` — natural-language hints
- `target_user_id` — for personalized cells
- `eligible_product_ids` — ground-truth set satisfying hard constraints (for surfacing metrics)

## Treatment design

Treatments are config-driven (`configs/treatments.yaml`). Each cell toggles:

1. PDP quality: none / sparse / rich / sensory
2. Schema quality: none / basic / rich
3. MCP tool simulation (structured catalog records in context)
4. User profile: none / brand_local / cross_brand
5. Cross-surface consistency: consistent vs inconsistent price, availability, or attributes

Conflict injection (`surface_conflicts.py`) perturbs one surface deterministically per product so agents may see contradictory price or stock signals.

## Prompt construction

For each (query, treatment) the runner:

1. Selects a **shared context product set** (eligible products first, then seed-shuffled fillers) — identical across treatments for the same query.
2. Renders only the surfaces enabled by the treatment.
3. Instructs the model to return strict JSON: `rank`, `product_id`, `reason`, `cited_attributes`.

Runs are **interleaved** across treatments (not blocked by treatment) to reduce temporal drift confounds.

## Models

- **MockAgent:** deterministic baseline; no API keys.
- **API adapters:** OpenAI (implemented), Anthropic/Google/local (placeholders).

Model name, seed, prompt, raw response, and parse errors are logged per run.

## Evaluation metrics

| Metric | Module | Summary |
|--------|--------|---------|
| Surfacing | `evaluation/metrics.py` | Eligible products in recommendations; rank of first hit |
| Constraint satisfaction | `constraint_satisfaction.py` | Hard constraint pass rate over recommendations |
| Personalization | `personalization.py` | Overlap with hidden taste vector; disliked-note penalty |
| Faithfulness | `faithfulness.py` | Grounded cited attributes vs hallucinations |
| Surface reliance | `faithfulness.py` | Heuristic attribution to pdp/schema/mcp/profile |

## Statistical analysis

- Treatment-level summaries (`analysis/tables.py`)
- OLS regressions on treatment indicators (`analysis/regression.py`)
- Bootstrap confidence intervals
- Publication figures: matplotlib bar charts, heatmaps (`analysis/plots.py`)

## Reproducibility

All randomness flows from `random_seed` in config via `kint_probe.utils.seed`. Artifacts are JSONL/CSV under `data/` and `paper/`.

## Limitations

- Synthetic catalog; external validity to live commerce TBD.
- MCP is simulated in-context (not live tool-calling for all adapters).
- Surface reliance v1 is heuristic token overlap, not causal mediation.
- MockAgent is not a substitute for LLM behavior; used for pipeline validation only.
