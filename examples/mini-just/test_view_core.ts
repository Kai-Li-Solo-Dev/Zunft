import assert from "node:assert/strict";
import fs from "node:fs";
import {
  summarizePlan,
  formatDryRun,
  filterStepsByRecipe,
  type PlanStep,
} from "./core/view_core.ts";

if (process.argv.includes("--stdin")) {
  const steps = JSON.parse(fs.readFileSync(0, "utf8")) as PlanStep[];
  const summary = summarizePlan(steps);
  const dry_run = formatDryRun(steps);
  process.stdout.write(JSON.stringify({ summary, dry_run }) + "\n");
  process.exit(0);
}

const steps: PlanStep[] = [
  { step: 1, recipe: "lint", commands: ["echo lint"] },
  { step: 2, recipe: "build-app", commands: ["echo build-1.0", "echo package"] },
  { step: 3, recipe: "test", commands: ["echo test-1.0"] },
];

assert.deepEqual(summarizePlan(steps), {
  total_steps: 3,
  total_commands: 4,
  recipes: ["lint", "build-app", "test"],
});
assert.equal(formatDryRun([]), "(empty plan)");
assert.equal(
  formatDryRun(steps),
  "[1] lint\n  $ echo lint\n[2] build-app\n  $ echo build-1.0\n  $ echo package\n[3] test\n  $ echo test-1.0",
);
assert.deepEqual(
  filterStepsByRecipe(steps, "build").map((s) => s.recipe),
  ["build-app"],
);
console.log("PASS view_core.ts");
