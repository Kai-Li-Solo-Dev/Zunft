# Benchmark: `local-vault` Phase 1 — Zunft vs. Plain Agents (Rust + TypeScript)

> **Status: partial.** Groups A, B and D are scored (B and D twice: an original run and a rerun with usage logged). **Group C (agent + A's structure map) has not been run yet.**

**Question**: Starting from the same app-sized request — a local-first Markdown notes engine, Rust core + TypeScript graph/search ([`prompt.md`](prompt.md)) — how does the full Zunft pipeline compare with AI coding agents working alone?

## Groups

| | A — Zunft | B — Plain agent (Opus) | C — Agent + structure map | D — Plain agent (Haiku) |
|---|---|---|---|---|
| Code | [`examples/local-vault/`](../../examples/local-vault/) | run 1 [`baseline-b/`](baseline-b/), run 2 [`baseline-b2/`](baseline-b2/) | *not run yet* | run 1 [`baseline-d/`](baseline-d/), run 2 [`baseline-d2/`](baseline-d2/) |
| Input | `prompt.md` | `prompt.md` | `prompt.md` + A's `structure_map.md` | `prompt.md` |
| Models | Maintainer: Gemini 4 Neon; Architect/Auditor: `deepseek-chat`; Builder: `deepseek-v4.1-flash-1017` | Claude Opus 5.5, one fresh agent | Claude Opus 5.5 (planned) | Claude Haiku 5.5, one fresh agent |

B and D could not read Zunft files, the tests, or each other's work. Run 2 used a fresh agent per group with the same `prompt.md`, each confined to an empty directory.

## How Scoring Works

Each group designed its own API, so the tests are **language-neutral JSON fixtures** ([`tests/fixtures.json`](tests/fixtures.json)) plus one thin adapter per group ([`tests/adapters/`](tests/adapters/)). Each adapter calls the group's **own** Rust and TypeScript functions and only translates formats. For the vault suite, A's adapter uses A's own `rust_cli scan` → A's own TS functions, exactly as A's `test_local_vault.ts` wires them.

| Suite | Cases | Expected answers from |
|---|---|---|
| `render` | 80 Markdown docs (+ language-class checks) | `markdown-it-py` in CommonMark mode with `html=False` |
| `wikirender` | 5 | hand-written (visible text only) |
| `extract` | 18 | hand-written |
| `rename` | 7 | hand-written |
| `vault` | 2 vaults, 62 checks | computed from the fixture notes |

`policy` items cover conventions the request does not fix (e.g. intraword `*`, `<ol start>`, numeric-only tags) and are reported separately, not counted as bugs.

Run: `cd tests && python3 check.py python3 adapters/adapter_a.py` (or `_b`, `_b2`, `_d`, `_d2`). Needs `rustc`, `cargo` (offline) and Node ≥ 22.

**Test integrity**: fixtures, generator, checker and reference adapter are fingerprinted in [`tests/SHA256SUMS`](tests/SHA256SUMS); all still match.
**Disclosed fixture fix (v1 → v2, before any group was scored)**: v1 rendered with raw HTML enabled and contained adjacent lists of the same type, which made a few expectations depend on CommonMark corner cases the request never asked for. v2 uses `html=False` and avoids those cases. v1 is kept as [`tests/fixtures.v1.json`](tests/fixtures.v1.json) / [`tests/SHA256SUMS.v1`](tests/SHA256SUMS.v1).

## Results

| | A — Zunft | B run 1 (Opus) | B run 2 (Opus) | D run 1 (Haiku) | D run 2 (Haiku) |
|---|---|---|---|---|---|
| `render` (hard) | 77/78 | 77/78 | 77/78 | **78/78** | **78/78** |
| `wikirender` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `extract` | 15/15 | 15/15 | 15/15 | 15/15 | 15/15 |
| `rename` | 7/7 | 7/7 | 7/7 | 7/7 | 7/7 |
| `vault` (hard) | 48/49 | **49/49** | **49/49** | **49/49** | **49/49** |
| policy items | 48/51 | 51/51 | 51/51 | 51/51 | 49/51 |

**What each group got wrong**

- **A**: `####### seven` renders as `<h7>` (the request limits headings to `#`–`######`; `<h7>` is not valid HTML). Vault `outgoing` also lists an unresolved link (`missing page`) — the request does not say whether outgoing links exclude broken ones, so this one is debatable. Policy: intraword `2 * 3 * 4` becomes emphasis, `<ol start="3">` is dropped, numeric-only tags (`#2026`) are kept.
- **B (both runs)**: `#notheading here` renders the tag as a `<span class="tag">`. This is a design choice (tags styled in HTML), not a crash, but it differs from the expected plain paragraph. Both Opus runs made the same choice.
- **D run 1**: none. **D run 2**: no hard failures; policy misses intraword `*` and `<ol start>` (same two as A).

## Size and Complexity (lizard, non-test code)

| | A — Zunft | B run 1 | B run 2 | D run 1 | D run 2 |
|---|---|---|---|---|---|
| Lines of code (nloc) | **290** | 2,416 | 1,581 | 1,510 | 1,509 |
| Functions | 25 | 204 | 136 | 111 | 127 |
| Max cyclomatic complexity | **9** | 28 | 22 | 15 | 21 |
| Functions over CCN 10 | **0** | 16 | 8 | 8 | 12 |
| Functions over CCN 15 | **0** | 8 | 3 | 0 | 4 |

*Correction*: the first version of this table labelled lizard's default warning count (CCN > 15) as "over CCN 10". Both thresholds are now shown.

## Cost

| Group | Usage |
|---|---|
| A — Zunft pipeline (Architect + Auditor + Builder), from `units/*/usage.jsonl` | 31 calls, 109,634 tokens, **$0.08** |
| A — Maintainer (Gemini 4 Neon), from session log | ~360k new tokens, 29 min |
| B run 2 — Claude Opus 5.5 | 108,183 tokens, 24 tool calls, 8.0 min |
| D run 2 — Claude Haiku 5.5 | 140,216 tokens, 19 tool calls, 6.0 min |
| B run 1 / D run 1 | not logged |

B and D figures are the agent tool's own total token count; it is not split into input and output, so no dollar figure is given for them, and they are not directly comparable with A's per-call API logs.

## Caveats

- **C has not been run.** Without C we cannot separate "the structure map helped" from "the pipeline helped".
- **Zunft changed during A's run**: the Maintainer fixed two Zunft bugs mid-run (`strip_code_fence()` truncating literal triple backticks; `max_tokens` raised to 8192). A therefore used a slightly newer Zunft than it started with.
- A has one run; B and D have two. Between runs, Opus's code shrank from 2,416 to 1,581 lines while its scores stayed identical; Haiku's size stayed the same while its complexity rose.

## Takeaways So Far

- **Correctness is essentially tied** on this task. All three groups pass nearly every hard check.
- **Zunft's code is far smaller and flatter**: 290 lines vs. 1,500–2,400 for the plain agents across four runs, and the only group with no function over CCN 10.
- **Zunft's misses follow the same pattern as earlier benchmarks**: its cases only cover what the spec spells out. `<h7>` slipped through because "at most six `#`" never made it into the unit spec, so no case tested it.
