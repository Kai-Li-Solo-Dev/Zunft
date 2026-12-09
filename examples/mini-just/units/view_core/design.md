### summarizePlan
- 拿到：`steps: PlanStep[]`
- 交出：`PlanSummary`
- 要做的事：validate each step has non-empty trimmed `recipe` string and `Array.isArray(commands)` (else throw `Error`); calculate `total_steps` as `steps.length`; calculate `total_commands` as sum of `s.commands.length` across all steps; extract `recipes` as array of recipe names in order; return `{ total_steps, total_commands, recipes }`
- 例子：
  - `[]` -> `{ total_steps: 0, total_commands: 0, recipes: [] }`
  - `[{ recipe: "build", commands: ["echo build"] }]` -> `{ total_steps: 1, total_commands: 1, recipes: ["build"] }`
  - `[{ recipe: "lint", commands: ["echo lint"] }, { recipe: "build", commands: ["echo build"] }]` -> `{ total_steps: 2, total_commands: 2, recipes: ["lint", "build"] }`

### formatDryRun
- 拿到：`steps: PlanStep[]`
- 交出：`string`
- 要做的事：validate `steps` is array (else throw `Error`); if empty return `"(empty plan)"`; for each step format as `"[<step>] <recipe>"` followed by each command indented as `"  $ <cmd>"`; join formatted steps with `"\n"`
- 例子：
  - `[]` -> `"(empty plan)"`
  - `[{ recipe: "build", commands: ["echo build"] }]` -> `"[1] build\n  $ echo build"`
  - `[{ recipe: "lint", commands: ["echo lint"] }, { recipe: "build", commands: ["echo build"] }]` -> `"[1] lint\n  $ echo lint\n[2] build\n  $ echo build"`

### filterStepsByRecipe
- 拿到：`steps: PlanStep[]`, `prefix: string`
- 交出：`PlanStep[]`
- 要做的事：validate `steps` is array and `typeof prefix === "string"` (else throw `Error`); return new array of shallow-copied steps whose `recipe` starts with `prefix`, preserving order
- 例子：
  - `[]`, `"build"` -> `[]`
  - `[{ recipe: "build", commands: ["echo build"] }]`, `"build"` -> `[{ recipe: "build", commands: ["echo build"] }]`
  - `[{ recipe: "lint", commands: ["echo lint"] }, { recipe: "build", commands: ["echo build"] }]`, `"lint"` -> `[{ recipe: "lint", commands: ["echo lint"] }]`

## Requirement Coverage
- 1: summarizePlan
- 2: formatDryRun
- 3: filterStepsByRecipe
