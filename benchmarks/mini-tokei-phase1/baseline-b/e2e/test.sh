#!/usr/bin/env bash
# E2E check: runs ./run.sh on a copy of e2e/fixture and diffs against e2e/expected.txt.
# The fixture's ignore file is stored as `dot-gitignore` so that the outer git
# repository does not itself ignore (and drop) the fixture files.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
WORK="$ROOT/build/e2e-work"
rm -rf "$WORK"
mkdir -p "$WORK"
cp -R "$HERE/fixture/." "$WORK/"
mv "$WORK/dot-gitignore" "$WORK/.gitignore"

"$ROOT/run.sh" "$WORK" > "$ROOT/build/e2e-actual.txt"
if diff -u "$HERE/expected.txt" "$ROOT/build/e2e-actual.txt"; then
  echo "e2e: OK"
else
  echo "e2e: FAILED (see diff above)" >&2
  exit 1
fi
