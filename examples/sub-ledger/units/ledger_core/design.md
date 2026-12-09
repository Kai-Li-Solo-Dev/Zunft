### validate_subscription
- 拿到：`sub: Dict` (包含 `id`, `name`, `amount_cents`, `cycle`, `next_due`, `category`, `active`)
- 交出：`Dict` (验证并标准化后的订阅字典)
- 要做的事：Verify `isinstance(sub, dict)` else raise `ValueError`; assign `sid, name, amt, cycle, due = sub.get("id"), sub.get("name"), sub.get("amount_cents"), sub.get("cycle"), sub.get("next_due")` and `cat, active = sub.get("category", "general"), sub.get("active", True)` on 2 lines; validate in a single `if not (isinstance(sid, str) and sid.strip() and isinstance(name, str) and name.strip() and type(amt) is int and amt > 0 and cycle in ("weekly", "monthly", "yearly") and isinstance(due, str) and len(due) == 10 and isinstance(cat, str) and isinstance(active, bool)): raise ValueError("invalid subscription")`; call `date.fromisoformat(due)`; return `{"id": sid.strip(), "name": name.strip(), "amount_cents": amt, "cycle": cycle, "next_due": due, "category": cat.strip() or "general", "active": active}`.
- 例子：
  ```python
  validate_subscription({"id": "vps", "name": "VPS Box", "amount_cents": 1200, "cycle": "yearly", "next_due": "2026-01-31", "category": "infra", "active": True})
  # 返回: {"id": "vps", "name": "VPS Box", "amount_cents": 1200, "cycle": "yearly", "next_due": "2026-01-31", "category": "infra", "active": True}
  validate_subscription({"id": " ", "name": " ", "amount_cents": 0, "cycle": "invalid", "next_due": "2026-02-30", "category": "", "active": False})
  # 抛出 ValueError
  ```

### monthly_cost_cents
- 拿到：`sub: Dict` (包含 `amount_cents`, `cycle`, `active`)
- 交出：`int` (每月成本，单位为分)
- 要做的事：如果 `active` 为 `False` 返回 `0`；否则根据 `cycle` 计算每月成本：`weekly` -> `round(amount_cents * 52 / 12)`，`monthly` -> `amount_cents`，`yearly` -> `round(amount_cents / 12)`；返回计算结果。
- 例子：
  ```python
  monthly_cost_cents({"amount_cents": 1200, "cycle": "yearly", "active": True})
  # 返回: 100
  monthly_cost_cents({"amount_cents": 1200, "cycle": "invalid", "active": True})
  # 抛出 ValueError
  monthly_cost_cents({"amount_cents": 1200, "cycle": "yearly", "active": False})
  # 返回: 0
  ```

### advance_next_due
- 拿到：`next_due: str` (ISO 日期), `cycle: str` (周期), `as_of: str` (ISO 日期)
- 交出：`str` (更新后的 ISO 日期)
- 要做的事：验证 `next_due` 和 `as_of` 为有效的 ISO 日期；验证 `cycle` 为 `"weekly"`, `"monthly"`, 或 `"yearly"`；根据 `cycle` 更新 `next_due`：`weekly` 加 7 天，`monthly` 加 1 个月并调整到目标月份的最后一天，`yearly` 加 1 年并调整闰年 2 月 29 日到 2 月 28 日；返回更新后的日期。
- 例子：
  ```python
  advance_next_due("2026-01-31", "monthly", "2026-02-15")
  # 返回: "2026-02-28"
  advance_next_due("2026-01-31", "invalid", "2026-02-15")
  # 抛出 ValueError
  advance_next_due("2026-02-30", "monthly", "2026-02-15")
  # 抛出 ValueError
  ```

### upcoming_renewals
- 拿到：`subs: List[Dict]` (订阅列表), `as_of: str` (ISO 日期), `within_days: int` (天数)
- 交出：`List[Dict]` (即将到期的订阅列表)
- 要做的事：验证 `as_of` 为有效的 ISO 日期；验证 `within_days` 为非负整数；过滤出 `active` 为 `True` 且 `next_due` 在 `as_of` 后 `within_days` 天内的订阅；为每个订阅添加 `days_until` 字段；按 `(next_due, id)` 排序；返回过滤并排序后的列表。
- 例子：
  ```python
  upcoming_renewals([{"id": "vps", "next_due": "2026-01-31", "active": True}], "2026-01-15", 30)
  # 返回: [{"id": "vps", "next_due": "2026-01-31", "active": True, "days_until": 16}]
  upcoming_renewals([{"id": "vps", "next_due": "2026-01-31", "active": False}], "2026-01-15", 30)
  # 返回: []
  upcoming_renewals([{"id": "vps", "next_due": "2026-01-31", "active": True}], "invalid", 30)
  # 抛出 ValueError
  ```

### summarize_ledger
- 拿到：`subs: List[Dict]` (订阅列表)
- 交出：`Dict` (汇总信息)
- 要做的事：计算 `active_count` (活跃订阅数量)；计算 `monthly_total_cents` (所有活跃订阅的每月成本总和)；计算 `yearly_total_cents` (`monthly_total_cents * 12`)；计算 `by_category` (按类别汇总的每月成本，按类别排序)；返回汇总信息。
- 例子：
  ```python
  summarize_ledger([{"id": "vps", "amount_cents": 1200, "cycle": "yearly", "active": True, "category": "infra"}])
  # 返回: {"active_count": 1, "monthly_total_cents": 100, "yearly_total_cents": 1200, "by_category": {"infra": 100}}
  summarize_ledger([])
  # 返回: {"active_count": 0, "monthly_total_cents": 0, "yearly_total_cents": 0, "by_category": {}}
  ```
