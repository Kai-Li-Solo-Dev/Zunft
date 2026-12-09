// Reads `loccount` TSV from stdin and prints the summary report.
// Usage: node --experimental-strip-types ts/main.ts [--json] < counts.tsv
import { readFileSync } from "node:fs";
import { aggregate, formatReport, parseTsv } from "./aggregate.ts";

const json = process.argv.includes("--json");
const input = readFileSync(0, "utf8");
const summary = aggregate(parseTsv(input));
process.stdout.write(json ? JSON.stringify(summary, null, 2) + "\n" : formatReport(summary));
