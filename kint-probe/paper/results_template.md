# Results — Kint-PROBE

**Run batch:** `_fill from data/runs/<batch_id>/manifest.json`_  
**Models:** `_fill`_  
**Date analyzed:** `_fill`_

> Do not interpret placeholder sections as findings. Replace with empirical results after the main run.

---

## Main results

### Surfacing

_Summary table: `paper/tables/treatment_summary.csv` or `data/results/<batch_id>/summary_metrics.csv`_

- Figure: `paper/figures/surfacing_rate_by_treatment.png`
- Key finding: _TBD_

### Ranking

- Figure: `paper/figures/rank_by_treatment.png`
- Mean first eligible rank by treatment: _TBD_

### Constraint satisfaction

- Figure: `paper/figures/constraint_satisfaction_by_treatment.png`
- MCP vs non-MCP contrast on `constraint_heavy` queries: _TBD_

### Personalization

- Figure: `paper/figures/personalization_lift.png`
- Brand-local vs cross-brand vs none: _TBD_

### Faithfulness and hallucinations

- Figure: `paper/figures/faithfulness_by_treatment.png`
- Hallucination rate by treatment: _TBD_

### Model × treatment

- Figure: `paper/figures/model_treatment_heatmap_faithfulness.png`
- Interaction notes: _TBD_

---

## Regression summaries

Paste or link coefficients from `data/results/<batch_id>/regressions.json`:

| Outcome | Key predictors | Direction | p / CI |
|---------|----------------|-----------|--------|
| surfacing | has_mcp, has_schema, … | _TBD_ | _TBD_ |
| constraint_satisfaction | has_mcp, … | _TBD_ | _TBD_ |
| personalization | user_profile_scope, … | _TBD_ | _TBD_ |
| faithfulness | has_schema, has_mcp, consistency, … | _TBD_ | _TBD_ |

---

## Ablations

From `data/results/<batch_id>/ablations.csv`:

- Drop MCP: _TBD_
- Drop schema: _TBD_
- Profile scope: _TBD_

---

## Error analysis

- Parse failures / empty recommendations: _count, by model_
- Nonexistent product_ids recommended: _count_
- Top hallucinated attribute tokens: _list_
- Inconsistent-surface treatments (T6, T7): _patterns_

See notebook `04_error_analysis.ipynb`.

---

## Limitations

- Synthetic catalog only
- Simulated MCP in context for most runs
- Single domain (fragrance MVP)
- _Add run-specific limitations_

---

## Figures checklist

- [ ] `surfacing_rate_by_treatment.png`
- [ ] `rank_by_treatment.png`
- [ ] `constraint_satisfaction_by_treatment.png`
- [ ] `faithfulness_by_treatment.png`
- [ ] `personalization_lift.png`
- [ ] `model_treatment_heatmap_faithfulness.png`
