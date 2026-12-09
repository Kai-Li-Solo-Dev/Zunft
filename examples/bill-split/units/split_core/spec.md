# split_core Specification

## Goal
- Provide the pure TypeScript core for `bill-split`, a group expense splitter with exact integer-cent math and greedy minimum-transfer debt settlement.

## Requirements
1. **`normalizeExpense(exp: RawExpense): Expense`**: Validate `exp` is a non-null object with non-empty stripped `payer: string`, positive safe integer `amountCents: number`, and non-empty array `participants: string[]` of non-empty strings. Deduplicate and sort stripped `participants` alphabetically. Throw `Error` on any invalid input. Return `{ payer, amountCents, participants }`.
2. **`computeBalances(expenses: Expense[]): Record<string, number>`**: Given normalized expenses, compute each person's net balance in integer cents (`paid - owed`). For each expense, split `amountCents` equally among `participants` (`base = Math.floor(amountCents / n)`, `rem = amountCents % n`, first `rem` participants in sorted order pay `base + 1`, the rest pay `base`). Credit `payer` with `+amountCents` and debit each participant by their share. Return an object with keys sorted alphabetically.
3. **`settleDebts(balances: Record<string, number>): Transfer[]`**: Given a net balances map (sum must be 0, else throw `Error`), separate creditors (`> 0`) and debtors (`< 0`) sorted alphabetically by name. Greedily match the first debtor with the first creditor, transferring `min(-debt, credit)`, and emit `{ from, to, amountCents }` until all balances are zero.

## Scope & Boundaries
- Pure TypeScript (Node.js native strip-types compatible: no enums, no namespaces, no external imports).
- Zero disk I/O, zero network calls.
- Fail-Closed: invalid inputs throw `Error`.
