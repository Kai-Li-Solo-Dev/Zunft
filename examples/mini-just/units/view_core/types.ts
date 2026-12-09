export interface PlanStep {
  recipe: string;
  commands: string[];
}

export interface PlanSummary {
  total_steps: number;
  total_commands: number;
  recipes: string[];
}
