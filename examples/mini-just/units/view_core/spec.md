# view_core Specification

## Goal
- Provide a pure, deterministic TypeScript dry-run formatter, plan summary, and step filter for `mini-just`.

## Requirements
1. **`summarizePlan(steps: PlanStep[]): PlanSummary`**: Validate `steps` is an array where each item has non-empty trimmed `recipe` string and `Array.isArray(commands)` (else throw `Error`). Return `{ total_steps: steps.length, total_commands, recipes }` where `total_commands` is the sum of `s.commands.length` and `recipes` is the array of recipe names in order.
2. **`formatDryRun(steps: PlanStep[]): string`**: Validate `steps` is an array (else throw `Error`). Return `"(empty plan)"` if empty. Otherwise format each step as `"[<step>] <recipe>"` followed by each command indented as `"  $ <cmd>"`, joined by `"\n"`.
3. **`filterStepsByRecipe(steps: PlanStep[], prefix: string): PlanStep[]`**: Validate `steps` is an array and `typeof prefix === "string"` (else throw `Error`). Return a new array of shallow-copied steps whose `recipe` starts with `prefix`, preserving order without mutating input.

## Scope & Boundaries
- Pure TypeScript compatible with Node.js native `--experimental-strip-types` (no enums, no namespaces, no external npm imports).
- Shared types `PlanStep` and `PlanSummary` in `types.ts`.
- Zero disk/network I/O, zero mutation of inputs.
