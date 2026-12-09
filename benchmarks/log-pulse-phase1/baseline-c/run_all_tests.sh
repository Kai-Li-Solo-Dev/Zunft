#!/usr/bin/env bash
# Runs every unit test suite plus the end-to-end driver. Exits non-zero on first failure.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "== Rust: parse_core =="
(cd "$ROOT/units/parse_core" && cargo test --offline --quiet)

echo "== Python: metrics_core =="
(cd "$ROOT/units/metrics_core" && python3 -m pytest -q tests)

echo "== TypeScript: view_core =="
(cd "$ROOT/units/view_core" && node --experimental-strip-types --no-warnings --test test/view_core.test.ts)

echo "== End-to-end =="
python3 "$ROOT/e2e/run_e2e.py"
