# Origin Story: The 448-Line Function I Could No Longer Steer

> **English** | [繁體中文](origin-story.zh-TW.md)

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

## Honest Status: The Harness Itself, Measured

When this page was first written, Zunft's own code (then under `tools/`) had
**not** passed through its own gate: about 12,169 non-empty lines in 56 Python
files, 110 functions over CC 10 (22%), and the worst function was
`precheck_all` (225 lines). Those figures came from an earlier counter and are
kept here as the starting point.

Since then:

- **The package refactor is done** ([Issue #15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)):
  `tools/` became the `zunft/` package with a standard entry point and tests
  in `tests/`.
- **`precheck_all` was rebuilt through Zunft's own pipeline**
  ([`examples/dogfood-precheck/`](../examples/dogfood-precheck/)). By ruff C901
  it went from 59 to 4; the per-language checks now live in separate units.

Measured with ruff C901 on `zunft/` today (2026-12-10): 10,933 non-empty
lines in 64 Python files, 489 functions, **40 over CC 10** (8%), 8 over CC 20.
The worst are `parse_design_md` (41), `parse_structure_map` (30),
`build_product_facts` (26), `run_build` (24) and `run_direct` (22).

So the harness is still on the wrong side of its own rule, by less than
before. The remaining work, including a CI ratchet so no function can get more
complex, is tracked in [Issue #30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30).
