# Paper workspace

Dual-format paper artifacts for **PROBE** / **Kint-PROBE**.

## LaTeX (primary)

| Path | Role |
|------|------|
| `latex/main.tex` | Root document |
| `latex/sections/` | Section files (abstract → appendix) |
| `latex/references.bib` | Bibliography |
| `latex/figures/` | PNGs from `analyze_results.py` |

**Overleaf clone** (if used): `../6a191dd9475e18bcff98ac44/` — keep in sync with `latex/`.

```bash
# After analyze_results.py
bash scripts/sync_paper_figures.sh
# Compile locally
cd paper/latex && pdflatex main && bibtex main && pdflatex main
```

## Markdown (drafting / preregistration)

| File | Role |
|------|------|
| `preregistration.md` | Hypotheses, metrics, analysis plan (pre-results) |
| `methods.md` | Methods aligned with codebase |
| `results_template.md` | Fill after main run |

## Section map

| § | LaTeX | Content |
|---|-------|---------|
| — | `abstract.tex` | Your abstract + PROBE definition |
| 1 | `introduction.tex` | RQ + **five contributions** |
| 2 | `related_work.tex` | Agents, schema, RAG faithfulness |
| 3 | `probe_benchmark.tex` | Catalog, surfaces, reproducibility |
| 4 | `experimental_design.tex` | T₀–T₉ table, hypotheses H1–H5 |
| 5 | `metrics.tex` | Surfacing, constraints, personalization, faithfulness |
| 6 | `results.tex` | Placeholders + figure includes |
| 7 | `mechanisms.tex` | Surface reliance, conflicts |
| 8 | `implications.tex` | Brand / platform guidance |
| 9 | `limitations.tex` | |
| 10 | `conclusion.tex` | |

## Naming

- **PROBE** — benchmark name in the paper (Product Representation Ontology Benchmark for agentic commerce).
- **Kint-PROBE** — open-source implementation (`kint_probe/` package).
