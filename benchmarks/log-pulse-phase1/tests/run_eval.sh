#!/usr/bin/env bash
# Usage: run_eval.sh <parse_core.rs> <metrics_core.py> <view_core.ts>
# Scores one implementation with the three neutral conformance suites in this folder.
# Prints hard/policy pass counts per language. Exit code 0 always (it is a scorer, not a gate).
set -u
EVAL="$(cd "$(dirname "$0")" && pwd)"
RS="$(realpath "$1")"; PY="$(realpath "$2")"; TS="$(realpath "$3")"
WORK="$(mktemp -d)"

echo "== Rust parse_core"
# Load the implementation as a real module file (#[path]) so inner attributes and //! docs work.
printf '#[path = "%s"]\n#[allow(dead_code, unused_imports)]\npub mod parse_core;\ninclude!("%s");\n' "$RS" "$EVAL/parse_core_conformance.rs" > "$WORK/lib.rs"
if rustc --edition 2021 --test -A warnings "$WORK/lib.rs" -o "$WORK/t" 2> "$WORK/rustc.txt"; then
  "$WORK/t" --test-threads=1 2>&1 | grep -E "^test conformance" > "$WORK/rs.txt"
  python3 - "$WORK/rs.txt" <<'PY'
import sys,re
rows=[re.match(r"test conformance::(\S+) \.\.\. (ok|FAILED)",l) for l in open(sys.argv[1])]
rows=[r for r in rows if r]
hard=[r for r in rows if not r[1].startswith("policy_")]; pol=[r for r in rows if r[1].startswith("policy_")]
for r in rows:
    if r[2]!="ok": print("FAILED",r[1])
print(f"hard: {sum(r[2]=='ok' for r in hard)}/{len(hard)} passed; policy: {sum(r[2]=='ok' for r in pol)}/{len(pol)} passed")
PY
else
  echo "COMPILE ERROR"; head -20 "$WORK/rustc.txt"
fi

echo "== Python metrics_core"
cd "$EVAL"
for sel in "not policy" "policy"; do
  out=$(METRICS_CORE="$PY" python3 -m pytest -q -p no:cacheprovider -m "$sel" metrics_core_conformance.py 2>&1)
  echo "$out" | grep -E "^FAILED" | sed 's/ - .*//'
  echo "[$sel] $(echo "$out" | grep -E "^[0-9]+ (passed|failed)|passed|failed" | tail -1)"
done

echo "== TypeScript view_core"
VIEW_CORE="$TS" node --experimental-strip-types --no-warnings "$EVAL/view_core_conformance.ts"
rm -rf "$WORK"
