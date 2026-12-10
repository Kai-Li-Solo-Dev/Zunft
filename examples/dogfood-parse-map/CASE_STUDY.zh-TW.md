# 實戰案例：用兩關唯讀系統審查重建 `parse_structure_map`（PR #84）

> [English](CASE_STUDY.md) | **繁體中文**

## 背景
2026-12-10 稍早重構 `precheck_all`（[`examples/dogfood-precheck/`](../dogfood-precheck/CASE_STUDY.zh-TW.md)）時，單一 Maintainer 仍需人類手動喊停約 10 次才能防偏離。當晚我們在 issue #30 下一支肥函式（`parse_structure_map`，CC 30 → 1）上實測**兩層三權分立**：

- **Maintainer（提案者）**：Gemini 4 Neon（長上下文，管 repo 脈絡、寫 `structure_map.md`、`spec.md`、薄殼與跑 CLI）。
- **Overall Auditor（宏觀層）**：唯讀無狀態 Claude（`claude -p --tools "" --setting-sources project`），**只卡兩個節點**——進 KP1 前審 `structure_map.md`、收尾前審跨檔 `git diff`。硬邊界：只回 `PASS / FLAG / BLOCK`，**絕不給改寫方案或程式碼**。
- **微觀層**：Architect ＋ 盲建 Builder ＋ 本機 Gemma 4 12B CPT-LoRA 冷審（KP2b）＋ AST 複雜度門檻（KP3，`<= 6` 路）。
- **Human Owner（Kai）**：退回只在範圍與語意取捨時拍板。

## 每一層分別抓到什麼

| 階段 | 審查者 | 耗時 | 判決 | 抓到的問題 |
|---|---|---:|---|---|
| **Gate 1（KP1 前審 map）** | 唯讀 Claude | 14.6s | `FLAG`（0 `BLOCK`） | 抓出初稿漏寫的 3 個契約細節：佔位字掃全文 vs 段落、重複單元名未定義、cycle 錯誤格式未定義。零改寫說教。 |
| **KP2b（微觀冷審）** | 本機 Gemma 4 12B CPT-LoRA | 95.9s | `FLAG [HUMAN_DECISION]` | 抓出 `spec.md` REQ-1 用字歧義（「first marker found」是文字位置還是 tuple 順序）。升級給 Kai 一句 `"Sure"` 定案。 |
| **KP3（複雜度門檻）** | 確定性 AST | 51s | `BLOCK` | 13 支函式全過 156 題後，有 2 支超過 6 路（`match_required_sections` 7 > 6、`parse_meta_deps` 9 > 6）。照路由退回 `architect --only` 重簡化後全過。 |
| **Gate 2（收尾 diff）** | 唯讀 Claude | 34.0s | `FLAG`（0 `BLOCK`） | **抓到全套 235 題測試與 12B 冷審全都沒抓到的真行為漂移**：比對 `git diff` 裡刪除的舊正則與新模組後，一眼抓出 `UNIT_ROW_RE` 把列表前綴誤做成選填（`^(?:\d+[.、]\|[-*])?`），會讓散文行（如 `Note (x): y`）被當成單元。同時抓出中途修改 `structure_map.md` 漏改的兩處字樣。 |

## 為什麼 Gate 2 抓得到測試與 12B 漏掉的 bug？
`UNIT_ROW_RE` 的錯源在 Maintainer 自己寫的 `spec.md`（誤寫成 optional leading list marker）。因為下游 Architect、12B Auditor、盲建 Builder 與 158 題單元測試都忠實照這份 spec 實作與驗證，所以微觀層全數一致綠燈；只有無狀態冷讀 `git diff`、拿舊碼跟新碼對照的系統級 Auditor 一眼抓出退化。

修正完全走上游管線（改 `spec.md` → `architect --only parse_unit_line` → 12B `audit` → `build-unit` → `build`），並補上散文行與中文 `1、核心`（頓號後無空白）的回歸測試。Gate 2 第 2 輪確認實質問題清零，PR #84 6/6 CI 全綠合併。

## Auditor 代替不了的事
- **全套測試與 git 同步**：這輪犯的兩個機械失誤——沒先 `git fetch origin main` 就開分支、以及一開始把範本佔位字放進 KP1 撞到既有「開箱必過 `check-prep`」測試——是靠 `pytest` 與 GitHub 抓出來的。機械紀律應該硬化成 0-token 確定性檢查，而不是靠 LLM 提醒。
- **人類拍板**：語意取捨（REQ-1 tuple 順序）仍由人決定，但介入次數從前一次的 ~10 次喊停降到 1 次。
