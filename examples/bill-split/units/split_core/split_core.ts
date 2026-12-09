type RawExpense = {
  payer: string;
  amountCents: number;
  participants: string[];
};

type Expense = {
  payer: string;
  amountCents: number;
  participants: string[];
};

type Transfer = {
  from: string;
  to: string;
  amountCents: number;
};

export function normalizeExpense(exp: RawExpense | None): Expense {
  if (!exp || typeof exp !== "object") throw new Error("Invalid expense");
  const rawPayer = exp.payer, amt = exp.amountCents, rawParts = exp.participants;
  const checks = [typeof rawPayer === "string", typeof amt === "number", Number.isSafeInteger(amt), (amt as number) > 0, Array.isArray(rawParts)];
  if (!checks.every(Boolean)) throw new Error("Invalid expense");
  const payer = (rawPayer as string).trim();
  if (!payer || !(rawParts as unknown[]).every((p) => typeof p === "string")) throw new Error("Invalid expense");
  const participants = [...new Set((rawParts as string[]).map((p) => p.trim()).filter(Boolean))].sort();
  if (participants.length === 0) throw new Error("Invalid expense");
  return { payer, amountCents: amt as number, participants };
}

export function computeBalances(expenses: Expense[] | None): Record<string, number> {
  if (expenses === null || expenses === undefined) {
    throw new Error('Invalid expenses');
  }
  const balances: Record<string, number> = {};
  for (const expense of expenses) {
    const { payer, amountCents, participants } = expense;
    if (!(payer in balances)) balances[payer] = 0;
    balances[payer] += amountCents;
    const n = participants.length;
    const base = Math.floor(amountCents / n);
    const rem = amountCents % n;
    for (let i = 0; i < n; i++) {
      const p = participants[i];
      if (!(p in balances)) balances[p] = 0;
      balances[p] -= i < rem ? base + 1 : base;
    }
  }
  const sorted: Record<string, number> = {};
  for (const key of Object.keys(balances).sort()) {
    sorted[key] = balances[key];
  }
  return sorted;
}

export function settleDebts(balances: Record<string, number> | null): Transfer[] {
  if (!balances || typeof balances !== "object") throw new Error("Invalid balances");
  const entries = Object.entries(balances).sort(([a], [b]) => a.localeCompare(b));
  if (entries.reduce((s, [, v]) => s + v, 0) !== 0) throw new Error("Unbalanced");
  const debtors = entries.filter(([, v]) => v < 0).map(([n, v]) => [n, -v] as [string, number]);
  const creditors = entries.filter(([, v]) => v > 0).map(([n, v]) => [n, v] as [string, number]);
  const transfers: Transfer[] = [];
  let i = 0;
  let j = 0;
  while (i < debtors.length && j < creditors.length) {
    const amt = Math.min(debtors[i][1], creditors[j][1]);
    transfers.push({ from: debtors[i][0], to: creditors[j][0], amountCents: amt });
    debtors[i][1] -= amt;
    creditors[j][1] -= amt;
    if (debtors[i][1] === 0) i++;
    if (creditors[j][1] === 0) j++;
  }
  return transfers;
}
