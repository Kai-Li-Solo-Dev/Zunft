### validate_subscription
- 拿到：`sub: dict`，包含 `id`, `name`, `amount_cents`, `cycle`, `next_due`, `category`, `active`
- 交出：`dict`，包含驗證並標準化後的欄位
- 要做的事：檢查 `id` 和 `name` 是否為非空字串（去除空白）；檢查 `amount_cents` 是否為正整數（非布林值）；檢查 `cycle` 是否為 `"weekly"`, `"monthly"`, `"yearly"` 之一；檢查 `next_due` 是否為有效的 ISO 日期；檢查 `category` 是否為字串（去除空白，預設為 `"general"`）；檢查 `active` 是否為布林值（預設為 `True`）；若有任何無效或缺失的必填欄位，拋出 `ValueError`；回傳新的標準化字典，不修改輸入
- 例子：
  - `{"id": "vps", "name": "VPS Box", "amount_cents": 1200, "cycle": "yearly", "next_due": "2026-01-31", "category": "infra", "active": True}` -> 回傳相同字典
  - `{"id": " ", "name": " ", "amount_cents": 0, "cycle": "daily", "next_due": "2026-02-30", "active": "yes"}` -> 拋出 `ValueError`
  - `{"id": "vps", "name": "VPS Box", "amount_cents": 1200, "cycle": "yearly", "next_due": "2026-01-31"}` -> 回傳字典，`category` 為 `"general"`, `active` 為 `True`
- compare：路數 3、巢狀 1、行數 18（勝出：B）

### monthly_cost_cents
- 拿到：`sub: dict`，包含 `amount_cents`, `cycle`, `active`
- 交出：`int`，表示每月成本（以分為單位）
- 要做的事：若 `not sub.get("active", True)`，回傳 `0`；檢查 `cycle` 是否為 `"weekly"`, `"monthly"", `"yearly"` 之一（否則拋出 `ValueError`）；根據 `cycle` 計算每月成本：`weekly` -> `round(amount_cents * 52 / 12)`，`monthly` -> `amount_cents`，`yearly` -> `round(amount_cents / 12)`；回傳計算結果
- 例子：
  - `{"amount_cents": 1200, "cycle": "yearly", "active": True}` -> `100`
  - `{"amount_cents": 1200, "cycle": "monthly", "active": False}` -> `0`
  - `{"amount_cents": 1200, "cycle": "daily", "active": True}` -> 拋出 `ValueError`

### advance_next_due
- 拿到：`next_due: str` (ISO 日期), `cycle: str`, `as_of: str` (ISO 日期)
- 交出：`str`，表示新的 `next_due` 日期
- 要做的事：檢查 `next_due` 和 `as_of` 是否為嚴格有效的 ISO `YYYY-MM-DD` 日期（否則拋出 `ValueError`）；檢查 `cycle` 是否為 `"weekly"`, `"monthly"`, `"yearly"` 之一（否則拋出 `ValueError`）；記錄原始日數 `orig_day = due.day`；使用 `while due < as_of_date:` 重複推進：`weekly` 加 7 天，`monthly` 加 1 個月並以 `min(orig_day, calendar.monthrange(y, m)[1])` 夾緊日期，`yearly` 加 1 年並將非閏年 2 月 29 日夾緊為 2 月 28 日；若原本 `due >= as_of_date` 則不推進；回傳 ISO `YYYY-MM-DD` 字串
- 例子：
  - `"2026-01-31", "monthly", "2026-02-15"` -> `"2026-02-28"`
  - `"2026-01-31", "weekly", "2026-02-15"` -> `"2026-02-21"`
  - `"2026-03-01", "monthly", "2026-02-15"` -> `"2026-03-01"`
  - `"2024-02-29", "yearly", "2025-02-15"` -> `"2025-02-28"`
- compare：路數 4、巢狀 2、行數 13（勝出：B）

### upcoming_renewals
- 拿到：`subs: list[dict]`, `as_of: str` (ISO 日期), `within_days: int`
- 交出：`list[dict]`，包含即將到期的訂閱
- 要做的事：檢查 `as_of` 是否為有效的 ISO 日期；檢查 `within_days` 是否為非負整數（非布林值，否則拋出 `ValueError`）；過濾出所有 `active` 為 `True` 且 `0 <= (next_due - as_of).days <= within_days` 的訂閱；複製每個訂閱並新增 `"days_until": int` 欄位；按 `(next_due, id)` 排序；回傳新列表
- 例子：
  - `[{"id": "vps", "next_due": "2026-01-31", "active": True}], "2026-01-15", 30` -> `[{"id": "vps", "next_due": "2026-01-31", "active": True, "days_until": 16}]`
  - `[{"id": "vps", "next_due": "2026-01-31", "active": False}], "2026-01-15", 30` -> `[]`
  - `[{"id": "vps", "next_due": "2026-01-31", "active": True}], "2026-01-15", -1` -> 拋出 `ValueError`
- compare：路數 2、巢狀 1、行數 10（勝出：B）

### summarize_ledger
- 拿到：`subs: list[dict]`
- 交出：`dict`，包含總計資訊
- 要做的事：過濾 `s.get("active") is True` 的訂閱；呼叫同模組的 `monthly_cost_cents(s)` 計算每筆訂閱月費（禁止自行重寫週期換算）；計算 `active_count`、`monthly_total_cents`（所有啟用訂閱 `monthly_cost_cents(s)` 總和）、`yearly_total_cents`（`monthly_total_cents * 12`）、`by_category`（各啟用訂閱依 `s.get("category", "general")` 加總 `monthly_cost_cents(s)`，並依類別名稱排序）；回傳字典
- 例子：
  - `[{"id": "vps", "amount_cents": 1200, "cycle": "yearly", "active": True, "category": "infra"}]` -> `{"active_count": 1, "monthly_total_cents": 100, "yearly_total_cents": 1200, "by_category": {"infra": 100}}`
  - `[{"id": "vps", "amount_cents": 1200, "cycle": "yearly", "active": False, "category": "infra"}]` -> `{"active_count": 0, "monthly_total_cents": 0, "yearly_total_cents": 0, "by_category": {}}`
  - `[]` -> `{"active_count": 0, "monthly_total_cents": 0, "yearly_total_cents": 0, "by_category": {}}`

## Requirement Coverage
- 1: validate_subscription
- 2: monthly_cost_cents
- 3: advance_next_due
- 4: upcoming_renewals
- 5: summarize_ledger
