#!/usr/bin/env bash
# Re-run the mini-tokei phase-1 benchmark for groups A, B and C.
# Needs: go 1.22+, rustc, node 22+, python3, git; optional: lizard (pip install lizard) for complexity.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$HERE/tests"
echo "######## reference (git oracle + reference counter)"; python3 check.py python3 ref_adapter.py | grep -E "hard:|FAILED"
for g in A B C; do echo "######## $g"; python3 check.py python3 adapters/adapter.py "$g" | grep -E "hard:|FAILED|failed"; done
if command -v lizard >/dev/null; then
  echo "######## complexity (lizard): max CCN per file, functions over 10"
  A="$ROOT/examples/mini-tokei/core"; B="$HERE/baseline-b"; C="$HERE/baseline-c/units"
  for f in "A $A/ignore_core.go" "A $A/count_core.rs" "A $A/report_core.ts" \
           "B $B/go/ignore/ignore.go" "B $B/rust/src/lib.rs" "B $B/ts/aggregate.ts" \
           "C $C/ignore_core/ignore.go" "C $C/count_core/src/lib.rs" "C $C/report_core/report_core.ts"; do
    set -- $f
    lizard "$2" 2>/dev/null | awk -v g="$1" -v f="$(basename "$2")" '/^ *[0-9]+ +[0-9]+ +[0-9]+ +[0-9]+ +[0-9]+ /{n++; c=$2; s+=c; if(c>m){m=c; mf=$NF}; if(c>10) o++} END{split(mf,a,"@"); printf "%s %-16s funcs=%d avgCCN=%.1f maxCCN=%d (%s) over10=%d\n", g, f, n, (n?s/n:0), m, a[1], o}'
  done
fi
