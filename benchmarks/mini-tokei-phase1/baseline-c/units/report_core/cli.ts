// Reads count_core's JSON array on stdin and prints the summary report.
//   node --experimental-strip-types cli.ts [--json] < stats.json
import { aggregateByLanguage, computeTotals, formatReport, parseFileStats } from "./report_core.ts";

const chunks: Buffer[] = [];
for await (const c of process.stdin) chunks.push(c as Buffer);

const files = parseFileStats(Buffer.concat(chunks).toString("utf8") || "[]");
const summaries = aggregateByLanguage(files);
const totals = computeTotals(summaries);

if (process.argv.includes("--json")) {
  process.stdout.write(JSON.stringify({ languages: summaries, totals }) + "\n");
} else {
  process.stdout.write(formatReport(summaries, totals));
}
