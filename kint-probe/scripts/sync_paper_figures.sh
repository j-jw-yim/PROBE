#!/usr/bin/env bash
# Copy analysis figures into LaTeX figure directories (repo + optional Overleaf clone).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${ROOT}/paper/figures"
OVERLEAF="${OVERLEAF_DIR:-$(dirname "$ROOT")/6a191dd9475e18bcff98ac44/figures}"

if [[ ! -d "$SRC" ]]; then
  echo "No figures at $SRC — run: python scripts/analyze_results.py --latest"
  exit 1
fi

mkdir -p "${ROOT}/paper/latex/figures"
cp -f "${SRC}"/*.png "${ROOT}/paper/latex/figures/" 2>/dev/null || true

if [[ -d "$OVERLEAF" ]]; then
  cp -f "${SRC}"/*.png "${OVERLEAF}/"
  echo "[sync] figures -> ${OVERLEAF}"
fi

echo "[sync] figures -> ${ROOT}/paper/latex/figures"
