### normalizeExpense
- 拿到：`exp: RawExpense | None`
- 交出：`Expense` 或抛出 `Error`
- 要做的事：Verify `if (!exp || typeof exp !== "object") throw new Error("Invalid expense")`; read `const rawPayer = exp.payer, amt = exp.amountCents, rawParts = exp.participants`; check `const checks = [typeof rawPayer === "string", typeof amt === "number", Number.isSafeInteger(amt), (amt as number) > 0, Array.isArray(rawParts)]` and `if (!checks.every(Boolean)) throw new Error("Invalid expense")`; set `const payer = (rawPayer as string).trim()`; verify `if (!payer || !(rawParts as unknown[]).every((p) => typeof p === "string")) throw new Error("Invalid expense")`; set `const participants = [...new Set((rawParts as string[]).map((p) => p.trim()).filter(Boolean))].sort()`; if `participants.length === 0` throw `new Error("Invalid expense")`; return `{ payer, amountCents: amt as number, participants }`.
- 例子：
  - `{ payer: " Alice ", amountCents: 1000, participants: [" Bob ", "Alice"] }` -> `{ payer: "Alice", amountCents: 1000, participants: ["Alice", "Bob"] }`
  - `None` -> `Error: Invalid expense`
  - `{ payer: "", amountCents: -100, participants: [] }` -> `Error: Invalid expense`

### computeBalances
- 拿到：`expenses: Expense[] | None`
- 交出：`Record<string, number>` 或抛出 `Error`
- 要做的事：初始化空余额记录；遍历每个费用：将 `payer` 的余额增加 `amountCents`；计算每人应付份额（`base = Math.floor(amountCents / n)`，`rem = amountCents % n`）；将前 `rem` 个参与者的余额减少 `base + 1`，其余减少 `base`；返回按字母顺序排序的余额记录
- 例子：
  - `[{ payer: "Alice", amountCents: 1000, participants: ["Alice", "Bob"] }]` -> `{"Alice": 500, "Bob": -500}`
  - `None` -> `Error: Invalid expenses`
  - `[]` -> `{}`

### settleDebts
- 拿到：`balances: Record<string, number> | None`
- 交出：`Transfer[]` 或抛出 `Error`
- 要做的事：If `!balances || typeof balances !== "object"` throw `new Error("Invalid balances")`; get `entries = Object.entries(balances).sort(([a], [b]) => a.localeCompare(b))`; verify `entries.reduce((s, [, v]) => s + v, 0) === 0` else throw `new Error("Unbalanced")`; build `debtors = entries.filter(([, v]) => v < 0).map(([n, v]) => [n, -v] as [string, number])` and `creditors = entries.filter(([, v]) => v > 0).map(([n, v]) => [n, v] as [string, number])`; loop with indices `i = 0, j = 0` while `i < debtors.length && j < creditors.length`, transferring `amt = Math.min(debtors[i][1], creditors[j][1])`, pushing `{ from: debtors[i][0], to: creditors[j][0], amountCents: amt }`, subtracting `amt` from both and advancing `i` when `debtors[i][1] === 0` and `j` when `creditors[j][1] === 0`; return transfers.
- 例子：
  - `{"Alice": 500, "Bob": -500}` -> `[{"from": "Bob", "to": "Alice", "amountCents": 500}]`
  - `None` -> `Error: Invalid balances`
  - `{"Alice": 100}` -> `Error: Unbalanced`
