# Benchmark: `local-vault` Phase 1 — Zunft vs. Plain Agents (Rust + TypeScript)

> **Status: partial.** Groups A, B and D are scored. **Group C (agent + A's structure map) has not been run yet.**

**Question**: Starting from the same app-sized request — a local-first Markdown notes engine, Rust core + TypeScript graph/search ([`prompt.md`](prompt.md)) — how does the full Zunft pipeline compare with AI coding agents working alone?

## Groups

| | A — Zunft | B — Plain agent (Opus) | C — Agent + structure map | D — Plain agent (Haiku) |
|---|---|---|---|---|
| Code | [`examples/local-vault/`](../../examples/local-vault/) | [`baseline-b/`](baseline-b/) | *not run yet* | [`baseline-d/`](baseline-d/) |
| Input | `prompt.md` | `prompt.md` | `prompt.md` + A's `structure_map.md` | `prompt.md` |
| Models | Maintainer: Gemini 4 Neon; Architect/Auditor: `deepseek-chat`; Builder: `deepseek-v4.1-flash-1017` | Claude Opus 5.5, one fresh agent | Claude Opus 5.5 (planned) | Claude Haiku 5.5, one fresh agent |

B and D could not read Zunft files, the tests, or each other's work.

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

Run: `cd tests && python3 check.py python3 adapters/adapter_a.py` (or `_b`, `_d`). Needs `rustc`, `cargo` (offline) and Node ≥ 22.

**Test integrity**: fixtures, generator, checker and reference adapter are fingerprinted in [`tests/SHA256SUMS`](tests/SHA256SUMS); all still match.
**Disclosed fixture fix (v1 → v2, before any group was scored)**: v1 rendered with raw HTML enabled and contained adjacent lists of the same type, which made a few expectations depend on CommonMark corner cases the request never asked for. v2 uses `html=False` and avoids those cases. v1 is kept as [`tests/fixtures.v1.json`](tests/fixtures.v1.json) / [`tests/SHA256SUMS.v1`](tests/SHA256SUMS.v1).

## Results

| | A — Zunft | B — Opus | D — Haiku |
|---|---|---|---|
| `render` (hard) | 77/78 | 77/78 | **78/78** |
| `wikirender` | 5/5 | 5/5 | 5/5 |
| `extract` | 15/15 | 15/15 | 15/15 |
| `rename` | 7/7 | 7/7 | 7/7 |
| `vault` (hard) | 48/49 | **49/49** | **49/49** |
| policy items | 48/51 | 51/51 | 51/51 |

**What each group got wrong**

- **A**: `####### seven` renders as `<h7>` (the request limits headings to `#`–`######`; `<h7>` is not valid HTML). Vault `outgoing` also lists an unresolved link (`missing page`) — the request does not say whether outgoing links exclude broken ones, so this one is debatable. Policy: intraword `2 * 3 * 4` becomes emphasis, `<ol start="3">` is dropped, numeric-only tags (`#2026`) are kept.
- **B**: `#notheading here` renders the tag as a `<span class="tag">`. This is a design choice (tags styled in HTML), not a crash, but it differs from the expected plain paragraph.
- **D**: none.

## Size and Complexity (lizard, non-test code)

| | A — Zunft | B — Opus | D — Haiku |
|---|---|---|---|
| Lines of code (nloc) | **290** | 2,416 | 1,510 |
| Functions | 25 | 204 | 111 |
| Max cyclomatic complexity | **9** | 28 | 15 |
| Functions over CCN 10 | **0** | 8 | 0 |

## Cost

| | A — Zunft |
|---|---|
| Pipeline (Architect + Auditor + Builder), from `units/*/usage.jsonl` | 31 calls, 109,634 tokens, **$0.08** |
| Maintainer (Gemini 4 Neon), from session log | ~360k new tokens, 29 min |

B and D token costs were not logged in this run.

## Caveats

- **C has not been run.** Without C we cannot separate "the structure map helped" from "the pipeline helped".
- **Zunft changed during A's run**: the Maintainer fixed two Zunft bugs mid-run (`strip_code_fence()` truncating literal triple backticks; `max_tokens` raised to 8192). A therefore used a slightly newer Zunft than it started with.
- One run per group; LLM output varies between runs.

## Takeaways So Far

- **Correctness is essentially tied** on this task. All three groups pass nearly every hard check.
- **Zunft's code is far smaller and flatter**: about 1/8 the size of Opus's and 1/5 of Haiku's, with no function over the complexity cap.
- **Zunft's misses follow the same pattern as earlier benchmarks**: its cases only cover what the spec spells out. `<h7>` slipped through because "at most six `#`" never made it into the unit spec, so no case tested it.
