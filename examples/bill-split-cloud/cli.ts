// bill-split thin shell ([guard].shell): file I/O and exit codes only. Every rule lives in core/split_core.ts.
import { readFileSync } from "node:fs";
import { normalizeExpenses, computeBalances, settleDebts, formatReport } from "./core/split_core.ts";

const file = process.argv[2];
if (!file) {
  process.stderr.write("usage: node cli.ts <expenses.json>\n");
  process.exit(2);
}
try {
  const expenses = normalizeExpenses(JSON.parse(readFileSync(file, "utf8")));
  const balances = computeBalances(expenses);
  process.stdout.write(formatReport(balances, settleDebts(balances)));
} catch (err) {
  process.stderr.write(`error: ${err instanceof Error ? err.message : String(err)}\n`);
  process.exit(1);
}
