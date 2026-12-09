// Thin I/O adapter around view_core (not part of the pure core).
// stdin:  [ServiceMetric, ...]  (output of metrics_cli.py)
// stdout: {"summary": DashboardSummary, "cards": ServiceCard[]}

import { readFileSync } from "node:fs";
import { buildServiceCards, summarizeDashboard } from "./view_core.ts";

const metrics = JSON.parse(readFileSync(0, "utf8"));
const output = {
  summary: summarizeDashboard(metrics),
  cards: buildServiceCards(metrics, false),
};
process.stdout.write(JSON.stringify(output) + "\n");
