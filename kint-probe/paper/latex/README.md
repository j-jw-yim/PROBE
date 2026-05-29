# PROBE paper (Overleaf / git)

LaTeX source for **Do Agents Read the Schema?** / **PROBE**.

## Build

Compile `main.tex` with pdfLaTeX + BibTeX (or latexmk).

## Figures

After running Kint-PROBE analysis, copy figures into `figures/`:

```bash
cp ../kint-probe/paper/figures/*.png figures/
```

Or set `graphicspath` in `preamble.tex` to point at `kint-probe/paper/figures/`.

## Sync with codebase

Mirrored under `kint-probe/paper/latex/`. Keep both in sync when editing sections.

## Push to Overleaf

```bash
git add -A && git commit -m "Paper scaffold" && git push
```
