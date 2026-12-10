# Origin Story: Why Zunft Exists

> **Note on scope:** The numbers below are static measurements of the author's own prior projects — different repositories with different scopes, **not** a controlled benchmark. Controlled, same-prompt benchmarks (including runs where Zunft lost) live in [`benchmarks/`](../benchmarks/).

## What Actually Happened Without a Harness

I started learning programming in September 2026 and built my first tools with commercial AI coding assistants and no structural harness.

Things worked at first. Then each feature request stacked one more layer onto the existing code: an extra branch here, a fallback there, a helper pasted inside a loop. Nothing broke all at once — until basic functions stopped working reliably and I could no longer steer the codebase or even tell where the AI had drifted from what I asked for.

Here is what those earlier codebases looked like when measured with Zunft's AST cyclomatic complexity checker (`tools/judge1/core/簡單分數.py`):

| Project (Author's Own History) | Python Files | Non-Empty LOC | Functions | Avg CC | Max CC | Functions > CC 10 | Worst Single Function |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Control Plane Baseline** (Sep 2026, no harness) | 17 | 2,903 | 148 | 3.80 | **29** | 10 | `local_ai_key.py::handle_engine_intent` (**180 lines, CC 29**) |
| **Original `judge` harness** (v0, no harness) | 178 | **22,371** | 1,331 | 7.64 | **274** | **267** | `stage_run.py::ask_bolt_tools` (**448 lines, CC 274**) |
| **Zunft Board core** (`harness_status.py`, dogfooded with Zunft) | 1 | 85 | 7 | 6.86 | 12 | 2 | `build_unit_stages` (**22 lines, CC 12**) |
| **`local-vault` example** (hardened Zunft, Rust + TS combined) | — | **290** | 11 | — | **9** | **0** | All functions ≤ 37 lines |

One 448-line function with a cyclomatic complexity of **274** (`ask_bolt_tools`), sitting inside a 22,371-line repository with **267 functions above complexity 10**, is what "AI expansion" looks like in practice. By that point, neither I nor the AI could safely modify it without breaking something else.

## What Changed

Zunft was written from scratch around four lessons from that failure:

1. **Make the map the source of truth, not the generated code.** If the structure drifts, fix `structure_map.md` / `spec.md`, throw the generated unit away, and rebuild — don't keep patching a 448-line function.
2. **Enforce complexity in code, not prompts.** Asking an LLM to "keep functions simple" fails over time. Mechanical gates (`check-design`, `compare-save`, `build-unit`, `build`) reject oversized functions before they land.
3. **Separate reading, auditing, and writing.** A cold Auditor with zero chat history checks for spec contradictions; a blind Builder writes one function at a time without seeing the test cases.
4. **Keep the human as the stop button.** Zunft does not replace judgment — it surfaces signals (repeated gate failures, audit `FLAG`s, complexity drift) early enough for a human to press stop before a 274-CC monster forms.
