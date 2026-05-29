# Kint-PROBE: A Causal Benchmark for Product Surfacing in Agentic Commerce

**Kint-PROBE** is a research-grade experimental pipeline for studying how LLM shopping agents recommend products when product information is exposed through multiple parallel commerce surfaces: PDP/web copy, JSON-LD schema, MCP-style catalog tools, and user taste profiles.

This repository is **not** a demo app. It is designed to support reproducible factorial experiments, deterministic evaluation, and statistical analysis for a preprint/workshop paper.

## Research question

When an LLM shopping agent recommends products, which product representation surfaces causally influence **surfacing**, **ranking**, **constraint satisfaction**, and **personalization**?

## Treatment axes

| Axis | Levels |
|------|--------|
| PDP | none, sparse, rich, sensory |
| JSON-LD schema | none, basic, rich |
| MCP catalog | off / on |
| User profile | none, brand-local, cross-brand |
| Cross-surface consistency | consistent, inconsistent price/availability/attributes |

Named treatments (see `configs/treatments.yaml`): `T0_PDP_SPARSE` … `T9_PDP_SCHEMA_MCP_CROSS_BRAND_PROFILE`.

## Synthetic catalog (MVP: fragrance)

Deterministic generation with seed `42` by default:

| Artifact | Count |
|----------|------:|
| Brands | 20 |
| Products | 300 |
| Users | 100 |
| Interactions | 2,000 |
| Queries | 200 |
| Treatments | 10 |

All data is synthetic. No real brands, consumers, or scraped PDPs.

## Install

Requires **Python 3.11+**.

```bash
cd kint-probe
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Optional API providers and MCP server:

```bash
pip install -e ".[api,server]"
cp .env.example .env        # add keys only if running API-backed agents
```

The full pipeline runs **without API keys** using `MockAgent`.

## Quick start

```bash
# 1. Generate synthetic catalog
python scripts/generate_all.py

# 2. Run a cheap pilot (mock agent, 12 queries)
python scripts/run_pilot.py

# 3. Evaluate the latest run batch
python scripts/evaluate_run.py --latest

# 4. Analyze: tables, regressions, figures
python scripts/analyze_results.py --latest
```

Full experiment (configurable in `configs/experiment.yaml`):

```bash
python scripts/run_experiment.py
python scripts/evaluate_run.py --run-id <batch_id>
python scripts/analyze_results.py --run-id <batch_id>
```

Export paper tables from the latest batch:

```bash
python scripts/export_paper_tables.py --latest
```

## Outputs

After generate → pilot → evaluate → analyze:

```text
data/generated/*.jsonl
data/runs/<batch_id>/raw_responses.jsonl
data/runs/<batch_id>/parsed_responses.jsonl
data/runs/<batch_id>/evaluation_results.jsonl
data/results/<batch_id>/summary_metrics.csv
paper/figures/*.png
paper/tables/*.csv
```

## Repository layout

```text
kint_probe/          Core library (schemas, generation, surfaces, agents, experiments, evaluation, analysis)
configs/             experiment.yaml, treatments.yaml, models.yaml, metrics.yaml
scripts/             CLI entrypoints
data/                generated catalog, run logs, aggregated results
notebooks/           Exploratory analysis notebooks
paper/               preregistration, methods, results templates; figures/tables from analysis
tests/               Unit and integration tests
```

## Configuration

- `configs/experiment.yaml` — models, repetitions, query cap, context size, pilot overrides
- `configs/treatments.yaml` — factorial treatment definitions (add cells without code changes)
- `configs/models.yaml` — provider aliases
- `configs/metrics.yaml` — evaluator weights and thresholds

## Agents

| Agent | Env | Notes |
|-------|-----|-------|
| `mock` | none | Deterministic; scores products by grounded tokens in prompt |
| `openai:gpt-4.1-mini` | `OPENAI_API_KEY` | Requires `[api]` extra |
| `anthropic:…` | `ANTHROPIC_API_KEY` | Placeholder adapter |
| `google:…` | `GOOGLE_API_KEY` | Placeholder adapter |
| `local:…` | — | Placeholder for local inference |

## MCP catalog server

`kint_probe.surfaces.mcp_catalog_server` exposes `CatalogService` (Python callable) and an optional FastAPI app:

```bash
uvicorn kint_probe.surfaces.mcp_catalog_server:app --reload
```

## Tests

```bash
pytest
```

## Notebooks

| Notebook | Purpose |
|----------|---------|
| `01_catalog_sanity_check.ipynb` | Validate generated catalog |
| `02_pilot_analysis.ipynb` | Inspect pilot runs |
| `03_main_results.ipynb` | Treatment-level summaries |
| `04_error_analysis.ipynb` | Hallucinations and parse failures |

## Paper artifacts

- **`paper/latex/`** — full LaTeX preprint (abstract, contributions, T₀–T₉, results placeholders). See `paper/PAPER.md`.
- `paper/preregistration.md` — hypotheses, metrics, analysis plan (fill before main run)
- `paper/methods.md` — methods draft
- `paper/results_template.md` — results placeholders

After analysis, sync figures into the LaTeX tree:

```bash
bash scripts/sync_paper_figures.sh   # copies to paper/latex/figures/ and Overleaf clone if present
```

## Reproducibility

1. Fix `random_seed` in `configs/experiment.yaml`.
2. Run `generate_all.py` with the same seed.
3. Run experiment; batch id is timestamped but per-cell seeds are deterministic.
4. Evaluate and analyze with the same batch id.

## Ethics and scope

- Synthetic data only; no claims about real-world agent behavior until empirical results are reported.
- Hidden fields (`ground_truth_embedding_tags`, `hidden_taste_vector_tags`) are **never** rendered to agents; they are evaluation-only.

## License

MIT
