#!/usr/bin/env bash
set -euo pipefail

: "${PR_BASE_SHA:?PR_BASE_SHA is required}"
: "${PR_HEAD_SHA:?PR_HEAD_SHA is required}"

protected_files=(
  docs/index.html
  docs/progreso.html
  PREDICCIONES.md
)

bad="$(git diff --name-only "${PR_BASE_SHA}...${PR_HEAD_SHA}" -- "${protected_files[@]}")"
if [[ -n "$bad" ]]; then
  echo "::error::Este PR modifica archivos generados por los bots: $bad"
  echo "Quítalos del PR (git checkout origin/main -- <archivo>). Se regeneran solos al fusionar (workflow pages-refresh)."
  exit 1
fi

echo "OK: el PR no toca archivos generados."
