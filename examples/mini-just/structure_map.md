# mini-just Structure Map

## 1. Reference Structure
- Peer Reference: **`casey/just`** (`github.com/casey/just`, `src/justfile.rs`, `src/recipe.rs`, `src/analyzer.rs`, `src/evaluator.rs`).
- Layering observed:
  1. Parsing & Evaluation (`justfile.rs`, `recipe.rs`, `evaluator.rs`): parses variable bindings (`key := "val"`), recipe headers (`name: dep1 dep2`), indented command lines, and `{{var}}` string interpolation; rejects duplicate recipes and undefined variables fail-closed.
  2. Static Semantic Analysis & Dependency Graph (`analyzer.rs`): validates all referenced dependencies exist, detects circular dependencies via DFS visiting/visited coloring, and deduplicates diamond dependencies in topological execution order.
  3. Dry-Run Formatting & Summary: renders a deterministic human-readable execution plan without executing shell side effects.

## 2. Current Structure
- Fresh 3-language product initialized under `examples/mini-just/`; no core implementation files exist yet.

## 3. Target Structure
- **Core Unit 1 (`units/parse_core`, Rust)**: pure stdlib Justfile parser & variable expander (`is_valid_ident`, `expand_vars`, `parse_justfile`).
- **Core Unit 2 (`units/plan_core`, Python)**: pure stdlib DAG validator, cycle detector, and topological execution planner (`validate_graph`, `plan_order`, `build_execution_plan`), designed so every function naturally stays within true AST cyclomatic complexity `<= 6`.
- **Core Unit 3 (`units/view_core`, TypeScript)**: pure Node.js native `.ts` plan summary, dry-run formatter, and step filter (`summarizePlan`, `formatDryRun`, `filterStepsByRecipe`).
- **Seam Dry-Run (1 real input end-to-end)**:
  - Input Justfile:
    ```
    ver := "1.0"
    lint:
      echo lint
    build: lint
      echo build-{{ver}}
    test: lint build
      echo test-{{ver}}
    ```
  - Rust `parse_justfile` -> `Justfile` with 3 recipes (`lint`, `build`, `test`) and expanded commands (`echo build-1.0`, `echo test-1.0`).
  - Python `build_execution_plan(recipes, "test")` -> deduplicated diamond order: `[1] lint`, `[2] build`, `[3] test` (`lint` runs once!).
  - TypeScript `formatDryRun(plan)` + `summarizePlan(plan)` -> `total_steps: 3, total_commands: 3`, formatted dry-run text.

## 4. Units
1. `parse_core` (lang: rust | deps: none): Pure Rust Justfile syntax parser and `{{var}}` interpolator
2. `plan_core` (lang: python | deps: none): Pure Python DAG dependency validator, cycle detector, and execution planner
3. `view_core` (lang: typescript | deps: none): Pure TypeScript execution plan summary, dry-run formatter, and filter
