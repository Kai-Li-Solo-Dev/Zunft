// Smoke test for the cloud-built bill-split: the core functions and the real CLI run from acceptance.json.
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { normalizeExpenses, computeBalances, settleDebts } from "./core/split_core.ts";

const here = dirname(fileURLToPath(import.meta.url));
const acceptance = JSON.parse(readFileSync(join(here, "acceptance.json"), "utf8"));
const trip = JSON.parse(readFileSync(join(here, "trip.json"), "utf8"));

const balances = computeBalances(normalizeExpenses(trip));
assert.deepEqual(balances, acceptance.expected.balances);
assert.deepEqual(settleDebts(balances), acceptance.expected.transfers);   // largest-first: 2 transfers, not 3
assert.deepEqual(balances, acceptance.expected.balances);                 // settleDebts left its input alone

const report = execFileSync(process.execPath, ["cli.ts", "trip.json"], { cwd: here, encoding: "utf8" });
assert.equal(report, acceptance.expected.report);

const bad = spawnSync(process.execPath, ["cli.ts", "units/split_core/mode.txt"], { cwd: here, encoding: "utf8" });
assert.equal(bad.status, 1);
assert.match(bad.stderr, /^error: /);
assert.equal(spawnSync(process.execPath, ["cli.ts"], { cwd: here }).status, 2);

// Usage bounds (one owner in types.ts) and §3a "names as typed".
assert.throws(() => normalizeExpenses([{ payer: "A", amountCents: 100000001, participants: ["B"] }]), /amountCents/);
assert.throws(() => normalizeExpenses([{ payer: "A", amountCents: 100, participants: [" "] }]), /empty/);
assert.deepEqual(Object.keys(computeBalances(normalizeExpenses([{ payer: "Amy", amountCents: 3, participants: ["amy", "Amy"] }]))),
  ["Amy", "amy"]);
console.log("bill-split-cloud tests passed:", JSON.stringify(acceptance.expected.transfers));
