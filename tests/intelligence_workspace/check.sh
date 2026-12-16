#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
for f in contract.ts labels.ts use-pilot.ts; do cmp "apps/web/modules/unified-intelligence/$f" "mobile/src/unified-intelligence/$f"; done
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
tsc --strict --target ES2022 --module commonjs --outDir "$out" apps/web/modules/unified-intelligence/contract.ts
CONTRACT_JS="$out/contract.js" node --test tests/intelligence_workspace/contract.cjs
