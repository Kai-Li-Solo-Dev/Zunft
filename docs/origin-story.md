# Origin Story: The 448-Line Function I Could No Longer Steer

I started learning programming in September 2026 and built my first harness (`judge` v0) with commercial AI coding assistants and no structural gates.

It worked at first. Then each feature request stacked one more branch, one more fallback, and one more special case onto the existing code. Nothing broke all at once — until basic functions stopped working reliably and I could no longer read, steer, or safely change what the AI had built.

When I finally ran a cyclomatic-complexity scan on that predecessor harness, the scar was obvious:

- **One single function** (`stage_run.py::ask_bolt_tools`): **448 lines**, **cyclomatic complexity 274**.
- **The whole predecessor harness**: 178 Python files, 22,371 non-empty lines, **267 functions over CC 10** (20% of all functions).

By that point, neither I nor the AI could touch it without breaking something else. That is what "AI expansion" looks like in practice.

## What Zunft Is

Zunft is the mechanical ban on that shape, applied to product units:

1. **The map is the source of truth; generated unit code is disposable.** When the structure drifts, fix `structure_map.md` / `spec.md`, throw the generated unit away, and rebuild instead of patching a 448-line function.
2. **Complexity is enforced by code, not prompts.** Mechanical gates (`check-design`, `compare-save`, `build-unit`, `build`) reject oversized functions before they land.
3. **Reading, auditing, and writing are separated.** A cold Auditor with zero chat history checks for spec contradictions; a blind Builder writes one function at a time without seeing the test cases.
4. **The human stays the stop button.** Zunft surfaces drift signals early enough for a human to press stop before a CC-274 function forms.

For controlled, same-task evidence (including runs where Zunft lost), see [`benchmarks/`](../benchmarks/).

## Honest Status: The Harness Itself Is Still on the Wrong Side of Its Own Rule

Zunft's own harness codebase (then under `tools/`, now the `zunft/` package) has **not** passed through its own gate yet: it is currently ~12,169 non-empty lines across 56 Python files, with **110 functions over CC 10** (22%). The worst function in the harness today is `precheck_all` in `zunft/pipeline/kp_precheck.py` (225 lines, ~CC 112), followed by `parse_design_md` (~CC 67), `run_direct` (~CC 55), and `run_build` (~CC 51).

Refactoring the harness itself into a clean package and bringing it under the same discipline it enforces on product units is tracked in [Issue #15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15).
