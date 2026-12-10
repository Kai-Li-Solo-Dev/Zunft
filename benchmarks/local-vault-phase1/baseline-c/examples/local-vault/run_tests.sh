#!/usr/bin/env sh
# Runs all Rust unit tests, TypeScript unit tests and the end-to-end test.
set -e
cd "$(dirname "$0")"
cargo test -q
cargo build -q -p vault_bridge
node --experimental-strip-types --no-warnings --test \
  units/graph_core/graph_core.test.ts \
  units/search_core/search_core.test.ts \
  tests/e2e.test.ts
