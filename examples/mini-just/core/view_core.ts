export interface PlanStep {
  recipe: string;
  commands: string[];
}

export interface PlanSummary {
  total_steps: number;
  total_commands: number;
  recipes: string[];
}

export function summarizePlan(steps: PlanStep[]): PlanSummary {
  let total_commands = 0;
  const recipes: string[] = [];

  for (const step of steps) {
    if (typeof step.recipe !== "string" || step.recipe.trim() === "") {
      throw new Error("Invalid plan step: recipe must be a non-empty string");
    }
    if (!Array.isArray(step.commands)) {
      throw new Error("Invalid plan step: commands must be an array");
    }
    total_commands += step.commands.length;
    recipes.push(step.recipe);
  }

  return {
    total_steps: steps.length,
    total_commands,
    recipes,
  };
}

export function formatDryRun(steps: PlanStep[]): string {
  if (!Array.isArray(steps)) {
    throw new Error("steps must be an array");
  }
  if (steps.length === 0) {
    return "(empty plan)";
  }
  return steps
    .map((step, index) => {
      const lines = [`[${index + 1}] ${step.recipe}`];
      for (const command of step.commands) {
        lines.push(`  $ ${command}`);
      }
      return lines.join("\n");
    })
    .join("\n");
}

export function filterStepsByRecipe(steps: PlanStep[], prefix: string): PlanStep[] {
  if (!Array.isArray(steps) || typeof prefix !== "string") {
    throw new Error("Invalid arguments");
  }
  return steps
    .filter((step) => typeof step.recipe === "string" && step.recipe.startsWith(prefix))
    .map((step) => ({ ...step, commands: [...step.commands] }));
}
