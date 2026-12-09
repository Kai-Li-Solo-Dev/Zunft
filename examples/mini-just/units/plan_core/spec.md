# plan_core Specification

## Goal
- Provide a pure, deterministic Python DAG dependency validator, cycle detector, and execution planner for `mini-just`.

## Requirements
1. **`validate_graph(recipes: list[dict]) -> dict[str, dict]`**: Validate `recipes` is a `list` of `dict`s where each has a non-empty `str` `"name"` (no duplicates) and a `list` `"deps"` of strings; build `{name: recipe}` map and verify every dep in every recipe exists in the map; raise `ValueError` on any violation.
2. **`plan_order(graph: dict[str, dict], target: str) -> list[str]`**: Verify `target` is in `graph` (else raise `ValueError`). Traverse dependencies in declared order using iterative or recursive DFS with `visiting` and `visited` sets: raise `ValueError("cycle detected")` if a cycle is found, and return deduplicated post-order recipe names (dependencies before dependents, diamond dependencies appear only once).
3. **`build_execution_plan(recipes: list[dict], target: str) -> list[dict]`**: Call `validate_graph(recipes)` and `plan_order(graph, target)`, returning a list of step dicts `{"step": idx, "recipe": name, "commands": list(graph[name].get("commands", []))}` with 1-based `step` indices.

## Scope & Boundaries
- Pure Python standard library only.
- Keep every function flat and simple (true AST cyclomatic complexity <= 6, nesting <= 3, <= 25 lines).
- Zero disk/network I/O, zero mutation of inputs.
