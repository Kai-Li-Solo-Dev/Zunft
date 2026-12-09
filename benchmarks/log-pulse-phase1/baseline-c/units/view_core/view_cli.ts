// Thin I/O shell around view_core (not part of the pure core).
// Reads metrics_cli JSON (`{"metrics": [...], ...}`) from stdin and prints
// `{"cards": [...], "unhealthy_cards": [...], "summary": {...}}` as JSON.
import { readFileSync } from "node:fs";
import { buildServiceCards, summarizeDashboard } from "./view_core.ts";

const payload = JSON.parse(readFileSync(0, "utf8"));
const metrics = payload.metrics;
const result = {
  cards: buildServiceCards(metrics, false),
  unhealthy_cards: buildServiceCards(metrics, true),
  summary: summarizeDashboard(metrics),
};
process.stdout.write(JSON.stringify(result) + "\n");
