#!/bin/sh
# Runs all Rust tests, builds the engine binary, then all TypeScript tests (unit + e2e).
set -e
cd "$(dirname "$0")"
cargo test --offline --manifest-path engine/Cargo.toml
cargo build --offline --manifest-path engine/Cargo.toml
node --experimental-strip-types --no-warnings --test ts/test/*.test.ts
