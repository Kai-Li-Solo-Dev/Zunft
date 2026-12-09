#!/usr/bin/env bash
# End-to-end runner: Go (filter paths) -> Rust (count lines) -> TypeScript (aggregate + report).
# Usage: ./run.sh [dir] [--json]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-.}"
shift || true
BIN="$HERE/build/bin"
mkdir -p "$BIN"

# Build quietly (both are incremental, so repeated runs are fast).
(cd "$HERE/go" && go build -o "$BIN/locfilter" ./cmd/locfilter)
(cd "$HERE/rust" && cargo build --release --offline --quiet)
cp "$HERE/rust/target/release/loccount" "$BIN/loccount"

"$BIN/locfilter" "$TARGET" \
  | "$BIN/loccount" "$TARGET" \
  | node --no-warnings --experimental-strip-types "$HERE/ts/main.ts" "$@"
