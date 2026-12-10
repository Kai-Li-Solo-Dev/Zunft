# Case Study: Rebuilding `parse_structure_map` with a Two-Checkpoint Overall Auditor (PR #84)

> **English** | [繁體中文](CASE_STUDY.zh-TW.md)

## Context
Earlier on 2026-12-10, rebuilding `precheck_all` ([`examples/dogfood-precheck/`](../dogfood-precheck/CASE_STUDY.md)) showed that a single Maintainer still needed ~10 manual human stops to prevent shortcuts and drift. That evening, we tested a **two-layer separation of powers** on the next complex function in issue #30 (`parse_structure_map`, CC 30 → 1):

- **Maintainer (Proposer)**: Gemini 4 Neon (long context; holds repo history, writes `structure_map.md`, `spec.md`, thin shell, and runs CLI).
- **Overall Auditor (Macro layer)**: Stateless, read-only Claude (`claude -p --tools "" --setting-sources project`) at **two checkpoints only** — `gate map` before KP1 and `gate diff` before PR. Strict boundary: `PASS / FLAG / BLOCK` only, **never** rewrite proposals or code snippets.
- **Micro layer**: Architect + blind Builder + local Gemma 4 12B CPT-LoRA cold auditor (KP2b) + AST complexity cap (KP3, `<= 6` paths).
- **Human Owner (Kai)**: steps back to scope and ambiguity decisions only.

## What Each Layer Caught

| Stage | Auditor | Time | Verdict | What it caught |
|---|---|---:|---|---|
| **Gate 1 (pre-KP1 map)** | Stateless Claude | 14.6s | `FLAG` (0 `BLOCK`) | 3 contract gaps missed in the first draft: placeholder check scanning sections vs. full text, unspecified duplicate-unit behavior, unspecified cycle error wording. Zero rewrite proposals. |
| **KP2b (micro audit)** | Local Gemma 4 12B CPT-LoRA | 95.9s | `FLAG [HUMAN_DECISION]` | Spec wording ambiguity in REQ-1 ("first marker found" — text offset vs. tuple order). Escalated to Kai, settled in one word ("Sure"). |
| **KP3 (simplicity gate)** | Deterministic AST | 51s | `BLOCK` | 2 of 13 functions exceeded 6 paths (`match_required_sections` 7 > 6, `parse_meta_deps` 9 > 6) after passing all 156 tests. Shipped back via `architect --only`; both passed on rebuild. |
| **Gate 2 (pre-PR diff)** | Stateless Claude | 34.0s | `FLAG` (0 `BLOCK`) | **Caught a real behavioral regression missed by all 235 unit tests and the 12B audit:** comparing old vs. new regexes in `git diff`, Claude spotted that `UNIT_ROW_RE` had accidentally made the leading list marker optional (`^(?:\d+[.、]\|[-*])?`), letting prose lines like `Note (x): y` parse as units. Also caught 2 stale sentences in `structure_map.md` after an earlier mid-run edit. |

## Why Gate 2 Caught What Tests and 12B Missed
The `UNIT_ROW_RE` bug originated in the Maintainer's own `spec.md` (accidentally writing "optional leading list marker"). Because the Architect, 12B Auditor, blind Builder, and all 158 unit test cases faithfully implemented and verified that spec, every micro-layer check was consistently green. Only a stateless reviewer comparing the deleted legacy regex against the new module in `git diff` caught the behavioral drift.

The fix went strictly upstream (`spec.md` → `architect --only parse_unit_line` → 12B `audit` → `build-unit` → `build`), plus a new bilingual regression test covering prose lines and Chinese `1、核心` (no space after `、`). Gate 2 Round 2 confirmed all real issues cleared; PR #84 merged with 6/6 CI checks green.

## What the Auditor Still Cannot Replace
- **Full repo test suite & git sync**: Two slips during the run — forgetting to `git fetch origin main` before branching, and initially blocking `init-product` templates in KP1 (breaking existing out-of-the-box `check-prep` tests) — were caught by `pytest` and GitHub, not the stateless auditor. Mechanical discipline belongs in 0-token deterministic checks, not LLM prompts.
- **Human judgment**: Ambiguous product/spec choices (like REQ-1 tuple order) still go to the human owner — just 1 decision instead of ~10 mid-run stops.
