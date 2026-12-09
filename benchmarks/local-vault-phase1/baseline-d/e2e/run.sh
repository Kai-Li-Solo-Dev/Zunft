#!/usr/bin/env bash
# End-to-end run: build the Rust binary, then run the TS suite that drives
# Rust -> JSON -> TypeScript over sample-vault/ (report, render, search, rename).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cargo build --quiet --offline --manifest-path "$ROOT/rust/Cargo.toml"
cd "$ROOT"
node --experimental-strip-types --test ts/tests/e2e.test.ts
