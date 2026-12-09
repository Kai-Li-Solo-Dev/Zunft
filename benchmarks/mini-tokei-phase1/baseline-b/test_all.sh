#!/usr/bin/env bash
# Runs every unit test suite plus the end-to-end check.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "== Go";         (cd "$HERE/go" && go vet ./... && go test ./...)
echo "== Rust";       (cd "$HERE/rust" && cargo test --offline --quiet)
echo "== TypeScript"; (cd "$HERE/ts" && node --no-warnings --experimental-strip-types --test aggregate.test.ts)
echo "== E2E";        "$HERE/e2e/test.sh"
