# 起源故事：那支我再也駕馭不了的 448 行函式

> [English](origin-story.md) | **繁體中文**

我從 2026 年 9 月開始學寫程式，用商用 AI 寫程式助手做出第一個 harness（`judge` v0），沒有任何結構閘門。

一開始能用。後來每個新功能，都在既有程式上多疊一個分支、一個備援、一個特例。沒有哪一刻突然全壞，直到基本功能開始不穩，我再也讀不懂、駕馭不了、也不敢改 AI 寫出來的東西。

最後我對那個前身 harness 跑了循環複雜度掃描，傷痕一目了然：

- **單一個函式**（`stage_run.py::ask_bolt_tools`）：**448 行**，**循環複雜度 274**。
- **整個前身 harness**：178 個 Python 檔、22,371 行非空行，**267 個函式超過 CC 10**（佔全部函式 20%）。

到那時，不管是我還是 AI，碰任何一處都會弄壞別處。這就是「AI 擴張」實際的樣子。

## Zunft 是什麼

Zunft 是對這種形狀的機械式禁令，套用在產品單元上：

1. **結構圖是真相來源，產生出來的單元程式可以丟。** 結構走偏時，改 `structure_map.md` / `spec.md`，把產生的單元丟掉重建，而不是去補一支 448 行的函式。
2. **複雜度由程式強制，不靠提示詞。** 機械閘門（`check-design`、`compare-save`、`build-unit`、`build`）在過大的函式落地前就擋下。
3. **讀、審、寫分開。** 零對話歷史的冷審查員檢查規格矛盾；盲寫的 Builder 一次寫一個函式，看不到測試題。
4. **人始終是停止鍵。** Zunft 把走偏的訊號提早浮上來，讓人能在 CC 274 的函式成形前按下停止。

同一任務的對照證據（包括 Zunft 輸掉的那幾次），見 [`benchmarks/`](../benchmarks/)。

## 誠實現況：Harness 自己的量測

這頁剛寫的時候，Zunft 自己的程式（當時在 `tools/`）**還沒**通過它自己的閘門：約 12,169 行非空行、56 個 Python 檔，110 個函式超過 CC 10（22%），最糟的是 `precheck_all`（225 行）。那些數字來自較早的計數工具，留在這裡當起點。

之後：

- **套件重構完成**（[Issue #15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)）：`tools/` 變成 `zunft/` 套件，有標準進入點，測試移到 `tests/`。
- **`precheck_all` 用 Zunft 自己的產線重建**（[`examples/dogfood-precheck/`](../examples/dogfood-precheck/)）。以 ruff C901 計，從 59 降到 4；各語言的檢查現在是分開的單元。

今天（2026-12-10）用 ruff C901 量 `zunft/`：64 個 Python 檔、10,933 行非空行、489 個函式，**40 個超過 CC 10**（8%），8 個超過 CC 20。最糟的是 `parse_design_md`（41）、`parse_structure_map`（30）、`build_product_facts`（26）、`run_build`（24）和 `run_direct`（22）。

所以 harness 仍站在自己規則的錯誤那一邊，只是比以前少。剩下的工作，包括讓任何函式都不能變得更複雜的 CI 棘輪，記在 [Issue #30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30)。
