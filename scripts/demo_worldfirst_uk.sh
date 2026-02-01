#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

python -m src.cli audit \
  --base-url "https://www.worldfirst.com/uk/" \
  --targets "${ROOT_DIR}/config/targets.worldfirst_uk.yaml" \
  --ruleset "geo10,geoplus" \
  --out-dir "${ROOT_DIR}/out" \
  --sample-pages 6

echo "Done. See ${ROOT_DIR}/out/"
