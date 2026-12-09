#!/usr/bin/env bash
# Re-run the whole phase-1 benchmark. Needs: pytest, hypothesis (pip install -e ".[dev]"), radon (pip install radon).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
A="$ROOT/examples/sub-ledger"
B="$HERE/baseline-claude"
cd "$HERE"

echo "== 1. Spec conformance (52 tests from spec.md)"
for g in a b; do
  echo "-- group $g"
  IMPL=impl_$g python3 -m pytest -q -p no:cacheprovider spec_conformance.py 2>&1 | grep -E "^FAILED|^[0-9]+ (passed|failed)" | sed 's/ - .*//'
done

echo "== 2. Each group's own tests"
(cd "$A" && python3 "$HERE/run_cases.py" && echo "A: cases_*.json all pass" && python3 -m pytest -q -p no:cacheprovider test_sub_ledger.py | tail -1)
(cd "$B" && python3 -m pytest -q -p no:cacheprovider tests | tail -1)

echo "== 3. Complexity (radon)"
if command -v radon >/dev/null; then
  echo "A: $(radon cc -a "$A/core/ledger_core.py" | tail -1)"
  echo "B: $(radon cc -a "$B/subtracker/logic.py" "$B/subtracker/models.py" "$B/subtracker/dates.py" | tail -1)"
else
  echo "radon not installed, skipping"
fi

echo "== 4. Mutation testing (each group's own tests)"
echo "-- A: core/ledger_core.py vs cases_*.json + test_sub_ledger.py"
python3 "$HERE/mutate.py" "$A/core/ledger_core.py" "$A" -- sh -c "python3 '$HERE/run_cases.py' && python3 -m pytest -q -x -p no:cacheprovider test_sub_ledger.py"
for f in logic models dates; do
  echo "-- B: subtracker/$f.py vs tests/"
  python3 "$HERE/mutate.py" "$B/subtracker/$f.py" "$B" -- python3 -m pytest -q -x -p no:cacheprovider tests
done
