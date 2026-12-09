import assert from "node:assert/strict";
import { normalizeExpense, computeBalances, settleDebts } from "./core/split_core.ts";

const e1 = normalizeExpense({ payer: " Alice ", amountCents: 1000, participants: ["Bob", "Alice"] });
const e2 = normalizeExpense({ payer: "Bob", amountCents: 400, participants: ["Alice", "Bob"] });
const balances = computeBalances([e1, e2]);
assert.deepEqual(balances, { Alice: 300, Bob: -300 });
const transfers = settleDebts(balances);
assert.deepEqual(transfers, [{ from: "Bob", to: "Alice", amountCents: 300 }]);
assert.throws(() => normalizeExpense({ payer: "", amountCents: -5, participants: [] }));
console.log("bill-split TypeScript tests passed:", JSON.stringify(transfers));
