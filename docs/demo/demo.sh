#!/usr/bin/env bash
# Zunft README demo: one unit from KP1 to KP4, with one gate block on purpose.
#
# This is a real run with the models in your own zunft.toml. Nothing is mocked.
# Record it with `asciinema rec --idle-time-limit 2`, which shortens the waits
# for the models; the first line on screen says so. See docs/demo/RECORDING.md.
set -u

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
export ZUNFT_LANG=en                          # English messages on screen
export ZUNFT_DATA_DIR="$(mktemp -d)"          # keep demo records out of your history
WORK="$(mktemp -d)/demo"
cp -r "$REPO/examples/dogfood-precheck" "$WORK"
U=units/python_param_types
# Start from the spec only: drop everything the pipeline generated in the dogfood run.
( cd "$WORK/$U" && rm -f design.md import.txt cases_*.json prompt_*.txt audit_report.md \
    python_param_types.py 場.jsonl usage.jsonl 設計_送出時.json .audit_pass.json .build_manifest.json 報告.txt )
cd "$WORK"

run()  { printf '\n\033[1;36m$ %s\033[0m\n' "$*"; sleep 1; "$@"; }
note() { printf '\n\033[2m# %s\033[0m\n' "$*"; sleep 2; }

clear
note "Zunft: one unit from KP1 to KP4. Real models; waiting is sped up."
run zunft check-prep "$U"                     || exit 1
run zunft architect "$U"                      || exit 1
run zunft audit "$U"                          || exit 1

note "Now change design.md after the audit passed..."
printf '\n\033[1;36m$ echo "<!-- edited after the audit -->" >> %s/design.md\033[0m\n' "$U"; sleep 1
printf '\n<!-- edited after the audit -->\n' >> "$U/design.md"
run zunft build-unit "$U"
note "Blocked: the Builder never ran. Audit the changed design again."

run zunft audit "$U"                          || exit 1
run zunft build-unit "$U"                     || exit 1
run zunft build "$U"                          || exit 1
note "Done: every function built blind, tested, and assembled."
