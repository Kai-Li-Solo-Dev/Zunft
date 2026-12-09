#!/usr/bin/env bash
# Thin end-to-end runner: Go filter -> Rust counter -> TypeScript report.
# Builds the Go and Rust CLIs, materializes the structure-map seam fixture in a
# temp dir, pipes it through all three stages, and asserts on each stage.
# Usage: e2e/run_e2e.sh   (exit 0 = pass)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

fail() { echo "E2E FAIL: $*" >&2; exit 1; }

# --- build ---------------------------------------------------------------
(cd "$ROOT/units/ignore_core" && GOFLAGS=-mod=mod GOPROXY=off go build -o "$WORK/filter" ./cmd/filter)
(cd "$ROOT/units/count_core" && cargo build --offline --quiet --release --target-dir "$WORK/target")
COUNT="$WORK/target/release/count_core"
REPORT=(node --experimental-strip-types --no-warnings "$ROOT/units/report_core/cli.ts")

# --- fixture (structure map seam dry-run) --------------------------------
FIX="$WORK/repo"
mkdir -p "$FIX/src" "$FIX/build"
printf 'build/\n*.tmp\n!keep.tmp\n' > "$FIX/.gitignore"
printf 'let u = "https://x"; // ok\n/* /* nested */ */\n\n' > "$FIX/src/main.rs"
printf 'fn ignored() {}\n' > "$FIX/build/keep.rs"
printf 'kept but no known language\n' > "$FIX/keep.tmp"
printf 'dropped\n' > "$FIX/drop.tmp"
cd "$FIX"

# --- stage 1: Go filter --------------------------------------------------
kept="$(printf 'src/main.rs\nbuild/keep.rs\nkeep.tmp\ndrop.tmp\n' | "$WORK/filter" -ignore .gitignore)"
[[ "$kept" == $'src/main.rs\nkeep.tmp' ]] || fail "filter output: $kept"
echo "[go]   kept: $(echo "$kept" | tr '\n' ' ')"

# --- stage 2: Rust counter -----------------------------------------------
stats="$(printf '%s\n' "$kept" | "$COUNT")"
expected='[{"path":"src/main.rs","language":"Rust","blanks":1,"comments":1,"code":1,"lines":3}]'
[[ "$stats" == "$expected" ]] || fail "count output: $stats"
echo "[rust] $stats"

# --- stage 3: TypeScript aggregate + report ------------------------------
json="$(printf '%s' "$stats" | "${REPORT[@]}" --json)"
expected_json='{"languages":[{"language":"Rust","files":1,"code":1,"comments":1,"blanks":1,"lines":3,"code_share_bps":10000}],"totals":{"files":1,"code":1,"comments":1,"blanks":1,"lines":3}}'
[[ "$json" == "$expected_json" ]] || fail "aggregate output: $json"
echo "[ts]   $json"

report="$(printf '%s' "$stats" | "${REPORT[@]}")"
echo "$report"
grep -Eq '^Rust +1 +3 +1 +1 +1 +100\.00%$' <<<"$report" || fail "report row missing"
grep -Eq '^Total +1 +3 +1 +1 +1 +100\.00%$' <<<"$report" || fail "report total missing"

echo "E2E PASS"
