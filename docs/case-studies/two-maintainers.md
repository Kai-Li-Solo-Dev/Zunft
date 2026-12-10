# Two Maintainers, one human: Zunft dogfood runs on 2026-12-10

On the same afternoon, two AI Maintainers drove Zunft on two different jobs, with the same human (Kai) stopping
them. This page puts the two runs side by side. Each run has its own detailed, timestamped case study:

- **Claude Code** — rebuild `precheck_all`, the harness's most complex function (#30):
  [`examples/dogfood-precheck/CASE_STUDY.md`](../../examples/dogfood-precheck/CASE_STUDY.md)
- **Antigravity** — add a brownfield scope guard (`scope_core`, allow / forbid lists for edits in an existing
  codebase, PR #48): [`units/scope_core/CASE_STUDY.md`](../../units/scope_core/CASE_STUDY.md)

The two columns below use only verified logs and timelines from each run's own case study and `usage.jsonl`.

## Side by side

| | Claude Code run | Antigravity run |
|---|---|---|
| Job | rebuild an existing harness function; behavior may change on purpose | new feature for existing codebases |
| Time (UTC+8) | 15:49–20:10 | 15:59–17:18 |
| Units built by Zunft | 5 units, 40 functions | 1 unit, 8 functions, 132 cases (83 lines, all CCN ≤ 6) |
| Architect | Claude, subscription CLI (`mode = "command"`) | DeepSeek V4.1 Flash, API |
| Auditor (cold, KP2b) | local Gemma 4 12B + CPT LoRA | local Gemma 4 12B + CPT LoRA |
| Builder (blind, KP3) | Claude, subscription CLI (one call went to local Gemma E4B by a harness bug) | local Gemma 4 E4B + LoRA, DeepSeek fallback |
| First shortcut | wrote map, spec and golden cases in one go without discussing; then wanted to lock the old behavior as the proof | hand-wrote the feature, skipping KP1–KP4 |
| Kai's stop | "U should discuss with me before moving on" | "Well, that means u wrongly use it, why not try this new one function with proper process to make it?" |
| Before any code | ~10 direction changes from Kai; structure-map run twice, the second time need-first | structure-map caught 5 design bugs + 3 environment traps |
| KP1 caught | `acceptance.json` said `real_run` before anything was built | missing spec sections; `"delivered"` instead of `"actual"` |
| KP2b audit FLAGs | 3: an old Go alias-import bug copied into the spec; a C case shape; two readings of a spec sentence | 1: a `None` input the design would crash on |
| KP3 simplicity gate | blocked 2 times (paths 8 / 7, then 7 → all ≤ 6) | blocked 3 functions (17 / 8 / 7 → 5 / 4 / 6) |
| Harness problems found | 8 (6 fixed in their own PRs) | stale cases after re-running the Architect; small-model literal quirks |
| Pipeline cost shown | $0 — 51 of 64 calls ran on the Claude subscription, which command mode cannot meter | $0.0714 API across 29 calls / 218,712 tokens (Architect 1 call $0.0700; local 12B Auditor 7 calls $0.0000; local E4B Builder + DeepSeek fallback 21 calls $0.0014) |

## What both runs show

1. **Both Maintainers cut a corner first, and the human stop is what made it a real Zunft run.** Neither shortcut
   was caught by a keypoint; both were caught by Kai asking whether this was the proper way.
2. **Each layer catches a different kind of problem.** In both runs: structure-map before any code, KP1 on the
   Maintainer's own documents, the cold 12B audit on spec/design contradictions, the KP3 gate on complexity
   *after all tests passed*.
3. **Complexity is caught late.** In both runs the gate fired only at KP3 and the Architect had to redo the design
   (Zunft issue #51 → PR #52 now passes the measured numbers back to the Architect).
4. **Re-running the Architect can leave stale cases.** Antigravity reconciled them by hand; the Claude run deleted
   the generated design / cases / prompts before each full rebuild, as the README says ("delete the generated code,
   and rebuild").
5. **Zunft builds the pure core; the shell is still the Maintainer's.** Both runs hand-wrote the thin I/O shell and
   the integration tests, and copied the generated core in unchanged.

## Where they differ

- **Where the time went.** The Claude run spent most of its first hour arguing the map with Kai: what
  `precheck_all` stands for, why it grew, whether a "language card" survives ten languages. It ended with a rule
  that needs no language knowledge in the harness. The Antigravity run reached code sooner, and its structure-map
  pass found concrete design bugs.
- **Language details by real use.** The Claude run settled C and TypeScript details by counting real cases (1178 C,
  161 TypeScript through real `tsc`), after Kai: "look at those languages in real appliance situations".
- **Less-travelled paths find harness bugs.** The Claude run used a subscription CLI as Builder (`writer: config`
  did not exist yet) and sent precheck through the exam sandbox. That surfaced six harness bugs no earlier run
  had hit. The Antigravity run used the author's hybrid presets, where its `writer: gemma4` happened to match the
  default — the same `writer` bug was there, unseen.
- **Cost visibility.** API runs are measurable to the cent; subscription CLI runs are not, and a $0 line must say so.

## How the two runs met

- Antigravity fixed three harness bugs found by the Claude run while both were running: PR #52 (Architect prompt
  without impossible tool steps, KP3 passes measured complexity), PR #53 (build-unit stuck after a failed run),
  PR #57 (the "no input" design format).
- Together, the two runs also surfaced two harness improvements shipped the same evening: PR #54 (louder
  `[MAINTAINER CHECK]` handoffs at KP1, KP2b, and `AGENTS.md` to catch shortcuts earlier) and PR #55
  (`[models.gate]` so `zunft gate diff` can use a dedicated system-level auditor like Claude in read-only command
  mode).
- The Claude run stopped at each harness bug (its rule: no `zunft/` change inside the run) and waited for the fix
  PR to merge before going on; every fix was its own small PR.
- **Measured effect on `zunft/` itself (after PR #48 + PR #58 merged):** max cyclomatic complexity in `zunft/`
  dropped from **114 → 67** (`precheck_all` removed), average CC dropped from **8.50 → 7.58**, and all new core
  units (`scope_core` + the 5 `precheck` units) sit strictly at **CCN ≤ 6**.

## How to Use Zunft Well (Playbook from These Two Runs)

If you want to reproduce what worked in both runs without hitting the same early traps, follow these five rules:

1. **Start from the need and real data, never from legacy code.**
   In `structure_map.md` and `spec.md`, state *what* the unit must do and the target language's real rules — never
   copy old implementation steps into `spec.md`. When refactoring existing behavior, check real inputs first (as in
   the 1,178 C cases and 161 TypeScript cases run through real `tsc`).
2. **Press stop the moment an AI Maintainer cuts a corner.**
   Both Claude Code (rushing past `structure-map` without discussion) and Antigravity (hand-writing `scope.py`
   instead of running KP1–KP4) tried to take shortcuts. Keypoints catch format, spec/design drift, and complexity;
   **only the human catches a Maintainer skipping the conversation or the pipeline**.
3. **Use the 80/20 split and match each model to its best role.**
   - Keep the fast 80% (thin I/O shells, UI, experiments, live ops) outside KP1–KP4, protected by `zunft scope`
     (per-worktree allow/forbid lock, `FLAG` log, `BLOCK` commit rejection) and `product_guard`.
   - Run KP1–KP4 on the 20% load-bearing pure core using cheap APIs or `$0` local GPUs (DeepSeek / local 12B / E4B).
   - Use a deep system-level model (such as Claude via `[models.gate]` in `zunft gate diff`) for cross-file PR
     and architecture audits rather than routine unit babysitting.
4. **Read the signals, fix upstream, and clear stale generated artifacts.**
   A KP2b `FLAG` or KP3 `BlockedGate` means the map, spec, or design needs simplification — never patch generated
   unit code by hand. Before a full re-architect, delete old generated `design.md` / `cases_*.json` / `prompt_*.txt`
   so stale test cases cannot drift from the new design.
5. **Keep harness fixes and product work in separate small PRs.**
   When a tool or environment bug appears mid-run, stop, open a tiny focused PR with a regression test (like
   PRs #49, #52, #53, #57), merge it, and then resume the product build.
