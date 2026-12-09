#!/usr/bin/env sh
# Runs every test suite: Rust unit + CLI integration, TypeScript unit, end-to-end.
set -eu
cd "$(dirname "$0")"
cargo test --offline --manifest-path rust/Cargo.toml
cargo build --release --offline --manifest-path rust/Cargo.toml
node --experimental-strip-types --no-warnings --test ts/test/*.test.ts
node --experimental-strip-types --no-warnings --test e2e/*.test.ts
