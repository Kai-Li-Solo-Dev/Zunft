[FLAG] kp-audit timeline_core (73.8s)

1. 欄位／命名／規格漂移
- **參數命名不一致**：`結構圖.md` 的 Dry-Run Trace 中將 `start_interval` 的參數命名為 `start`，但 `原話.md` 與 `設計.md` 統一規範為 `start_ts`。
- **標籤處理一致性**：`原話.md` 要求 `start_interval` 進行標籤正規化（strip/lowercase/deduplicate/sort），而 `stop_interval` 僅要求複製最後一項。此設計正確，確保了資料進入系統時即為標準化，避免了重複處理。

2. 冗餘或過度設計
- **排除邏輯已剔除**：`結構圖.md` 提到「合成排除日曆（weekends/holidays）」會增加引擎複雜度，且在「目標結構」中已明確標註為 **Omit**。目前規格純粹聚焦於時間線不重疊與標籤聚合，符合極簡設計原則。
- **計算邏輯模組化**：`interval_minutes` 被 `summarize_by_tag` 與 `format_daily_log` 共同調用，符合 DRY 原則，無冗餘。

3. 商業邏輯／互斥漏洞
- **空列表存取風險**：`stop_interval` 要求 `intervals` 非空且 `intervals[-1]["end"] is None`。若程式碼直接檢查 `intervals[-1]` 而未先判斷 `len(intervals) > 0`，在傳入空列表時會拋出 `IndexError` 而非規格要求的 `ValueError`。
- **時間順序檢查**：`start_interval` 已包含 `start_ts < intervals[-1]["end"]` 的檢查，有效防止了在已有結束時間的區塊之後插入重疊區塊的漏洞。

4. 現場關鍵反例缺口
- **字典排序定義模糊**：`summarize_by_tag` 要求「返回按標籤字母排序的字典」。在 Python 中，字典雖維持插入順序，但若要保證「字母排序」，實作時必須先對 Key 進行排序再建構字典，否則僅依賴插入順序可能導致測試失敗。
- **分鐘計算邊界**：`interval_minutes` 使用 `total_seconds() // 60`。若區塊長度為 59 秒，結果將為 0。需確認此行為是否符合「整分鐘」的商業定義（是否應向上取整或保留秒數）。

VERDICT: FLAG
