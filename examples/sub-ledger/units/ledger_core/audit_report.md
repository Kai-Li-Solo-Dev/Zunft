[FLAG] kp-audit ledger_core (17.0s)

### 1. 欄位／命名／規格漂移
- **`validate_subscription`**:
  - **結構圖.md** 中提到 `validate_subscription` 會去除 `id`/`name`/`category`，但 **原話.md** 和 **設計.md** 中明確指出這些欄位會被保留並進行驗證。
  - **結構圖.md** 中提到 `validate_subscription` 會驗證 `amount_cents > 0`，但 **原話.md** 和 **設計.md** 中明確指出 `amount_cents` 必須是正整數且不能是布林值。

### 2. 冗餘或過度設計
- **`monthly_cost_cents`**:
  - **結構圖.md** 中提到 `monthly_cost_cents` 會返回 `0` 如果 `not active`，但 **原話.md** 和 **設計.md** 中明確指出 `monthly_cost_cents` 會根據 `cycle` 計算每月成本，並且會返回 `0` 如果 `active` 為 `False`。這部分設計一致，沒有冗餘。

### 3. 商業邏輯／互斥漏洞
- **`advance_next_due`**:
  - **結構圖.md** 中提到 `advance_next_due` 會根據 `cycle` 更新 `next_due`，並且會調整到目標月份的最後一天，但 **原話.md** 和 **設計.md** 中明確指出 `advance_next_due` 會根據 `cycle` 更新 `next_due`，並且會調整到目標月份的最後一天。這部分設計一致，沒有漏洞。

### 4. 現場關鍵反例缺口
- **`upcoming_renewals`**:
  - **結構圖.md** 中提到 `upcoming_renewals` 會過濾出 `active` 為 `True` 且 `next_due` 在 `as_of` 後 `within_days` 天內的訂閱，但 **原話.md** 和 **設計.md** 中明確指出 `upcoming_renewals` 會過濾出 `active` 為 `True` 且 `next_due` 在 `as_of` 後 `within_days` 天內的訂閱。這部分設計一致，沒有缺口。

VERDICT: FLAG
