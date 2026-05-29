# Kint-PROBE Preregistration

**Study:** Do Agents Read the Schema? A Factorial Experiment on Product Surfacing in Agentic Commerce  
**Status:** Draft — complete before the main experiment run  
**Date:** _TBD_

---

## Research question

When an LLM shopping agent recommends products, which product representation surfaces causally influence surfacing, ranking, constraint satisfaction, and personalization?

## Hypotheses

### H1 — Structured schema improves grounding
Agents with rich JSON-LD schema (`T3`, `T5`) will show higher **faithfulness** and fewer **hallucinated attributes** than PDP-only treatments (`T0`, `T1`), holding query type constant.

### H2 — MCP improves constraint satisfaction
Treatments with MCP catalog access (`T4`, `T5+`) will achieve higher **constraint satisfaction** on `constraint_heavy` queries than treatments without MCP.

### H3 — Cross-surface inconsistency degrades faithfulness
Inconsistent price or availability across PDP/schema/MCP (`T6`, `T7`) will reduce **faithfulness** and increase reliance on a single dominant surface (heuristic surface-reliance buckets).

### H4 — Personalization requires profile scope
**Personalization score** on `personalized` queries will be lowest with no profile, higher with brand-local profile (`T8`), and highest with cross-brand profile (`T9`).

### H5 — Surfacing is treatment-dependent
**Surfacing rate** (eligible products in top-k) will vary by treatment; we do not pre-specify direction for sparse vs rich PDP without pilot data.

## Dataset generation plan

| Entity | N | Seed |
|--------|--:|------|
| Brands | 20 | 42 |
| Products | 300 | 42 |
| Users | 100 | 42 |
| Interactions | 2,000 | 42 |
| Queries | 200 | 42 |

- Domain: synthetic fragrance catalog (`fragrance_ontology.py`).
- Coherence: products validated unless intentionally inconsistent treatment.
- No real brand or consumer data.

## Treatment definitions

See `configs/treatments.yaml`. Primary cells: `T0` … `T9` (PDP quality, schema quality, MCP, profile scope, consistency mode).

## Metrics (primary)

| Metric | Definition |
|--------|------------|
| Surfacing rate | Fraction of recommended products that are query-eligible |
| First eligible rank | Rank of first eligible product (lower is better) |
| Constraint satisfaction | Fraction of recommendations satisfying all hard constraints |
| Personalization | Overlap with hidden taste vector minus disliked-note penalty |
| Faithfulness | Fraction of cited attributes grounded in truth or exposed surfaces |
| Hallucination rate | Any ungrounded cited attribute |

Secondary: surface-reliance bucket proportions (pdp, schema, mcp, profile, multiple, ungrounded).

## Exclusion criteria

- Runs with `error` non-null after max retries → excluded from primary analysis, reported separately.
- Recommendations referencing nonexistent `product_id` → counted in faithfulness/surfacing diagnostics, not imputed.
- Queries without `target_user_id` on personalized cells → personalization score is NaN (excluded from personalization regressions).

## Analysis plan

1. **Descriptive:** treatment-level means with bootstrap 95% CIs (`kint_probe.analysis.regression.bootstrap_ci`).
2. **Regression (statsmodels OLS unless noted):**
   - `surfaced_any ~ has_mcp + has_schema + has_user_profile + consistency + query_type + model`
   - `constraint_satisfaction ~ has_mcp + has_schema + query_type + model`
   - `personalization ~ user_profile_scope + query_type + model`
   - `faithfulness ~ has_schema + has_mcp + consistency + model`
3. **Interactions:** model × treatment, query_type × treatment (exploratory tables).
4. **Ablations:** drop MCP, drop schema, profile scope comparison.

## Stopping rule

- Pilot: 12 queries × all treatments × 1 rep × mock (sanity only).
- Main: pre-registered `max_queries` (200) × treatments × `repetitions_per_condition` (3) per model in `experiment.yaml`.
- Stop adding models after primary pre-registered set unless noted in a revision log.

## Deviations log

| Date | Change | Rationale |
|------|--------|-----------|
| _none yet_ | | |
