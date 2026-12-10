# Harness Map / Harness 地圖

> One line per file in `tools/`: what it does, who uses it, and what the refactor ([#15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)) will do with it.
> `tools/` 底下每個檔案一行：做什麼、誰在用、重構時會怎麼處理。
>
> "Used by" comes from a static scan of imports and script names. Product code is disposable; **this harness is not**, so this map is meant to be read.
> 「被誰使用」是靜態掃描 import 和腳本檔名的結果。產品程式碼可以丟，**harness 不能丟**，所以這份地圖是要讓人讀懂的。

**Moved so far / 已搬移：** batch 1 — `zunft/config.py`, `zunft/paths.py`, `zunft/cost_log.py`, `zunft/command_backend.py`; batch 2 — `zunft/data_dir.py`, `zunft/sandbox/`, `zunft/metrics/`; batch 3a — keypoint and helper modules; batch 3b — Architect, Builder, Auditor and `send.sh`; all into `zunft/pipeline/`; batch 4 — guard, board, status, doctor, init, rules; batch 5 — Scout; batch 6 — CLI / MCP server (`zunft/cli/`) (✅ below). Tests moved to `tests/`. **Phase 3 done:** `tools/` and `zunft_entry.py` are gone; the `zunft` command is `zunft.cli.main:main` (also `python -m zunft`), all `sys.path` manipulation is removed, and identifiers are English. Code still imports them under their old names (`from zunft import config as zunft_config`) so each move stays a pure move.

**Status / 狀態**
- **core**: on the main KP1→KP4 path / 主要產線上
- **support**: CLI, config, board, reports / CLI、設定、看板、報告
- **experimental**: research tools the code itself marks as 臨時 (temporary) / 程式自己標註為「臨時」的研究工具
- **removed in Phase 1** / 第 1 階段已刪除: `寫_architect_dsh.py`, `寫_deepseek.py`, `重放.py`/`.json`, `dsh_*.patch.yml` (5), `工人設定.json`, `工人_mcp.json`; Inkling, Flint, Bolt and Haiku presets; dsh and `連做.sh` runners; six old `實驗/` sandbox environments.

## How a unit flows through the files / 一個單元怎麼流過這些檔案

```
zunft (CLI) ─► server.py ─┬─ check-prep   ─► 關鍵點.py ─► kp_prep.py            (KP1)   [old names; see table for new paths]
                          ├─ architect    ─► 寫_architect_direct.py              (Architect)
                          ├─ check-design ─► 關鍵點.py ─► kp_design.py / kp_precheck.py  (KP2a)
                          ├─ audit        ─► audit_kp.py ─► kp_audit_pack.py     (KP2b)
                          ├─ build-unit   ─► 送.sh ─► 寫_code_direct.py ─► 考.py ─► core/入口.py ─► core/箱子.py  (KP3)
                          └─ build        ─► kp_build.py, assemble_py.py, product_guard/guard.py  (KP4)
```

## `tools/cli/`

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `bin/zunft` → **`zunft/cli/main.py`** ✅ | Command-line entry (`zunft = zunft.cli.main:main`; `python -m zunft` via `zunft/__main__.py`) | 命令列入口 | console script | support | done |
| `server.py` → **`zunft/cli/server.py`** ✅ | Registry of every command (`TOOLS`) and their implementations; also an MCP server | 所有指令的登記表（`TOOLS`）與實作；也是 MCP server | `bin/zunft` | core | moved; old-path shim removed in Phase 3 (run `python -m zunft.cli.server`) |
| `fact_report.py` → **`zunft/cli/fact_report.py`** ✅ | Assembles the factual report for one Builder run (`zunft report`) | 把一場 Builder 執行的事實整理成報告 | `server.py` | support | moved |
| `test_*.py` → **`tests/`** ✅ | All harness tests now live in `tests/` (Chinese-named ones renamed: `test_考` → `test_exam`, `test_關鍵點` → `test_keypoints`, `test_函式清單` → `test_function_list`, `test_已有的函式` → `test_passed_functions`, `test_看設計` → `test_design_mirror`) | 所有 harness 測試都在 `tests/` | CI | test | done |

## `tools/judge1/` — pipeline / 產線

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `關鍵點.py` → **`zunft/pipeline/keypoints.py`** ✅ | Thin facade over the four keypoint modules | 四道關卡模組的薄門面 | `server.py`, `送.sh`, `audit_kp.py`, `guard.py` … | core | moved |
| `kp_prep.py` → **`zunft/pipeline/kp_prep.py`** ✅ | KP1: reads mode, structure map, words, acceptance; checks readiness | KP1：讀模式、結構圖、原話、驗收，檢查施工準備 | `關鍵點.py`, `kp_*`, `status_io.py` | core | move |
| `kp_design.py` → **`zunft/pipeline/kp_design.py`** ✅ | KP2a: parses `design.md`, complexity thresholds, compiles prompts | KP2a：解析 `design.md`、複雜度門檻、編譯 prompt | `關鍵點.py`, `kp_build.py`, `kp_precheck.py` | core | move |
| `kp_precheck.py` → **`zunft/pipeline/kp_precheck.py`** ✅ | Prompt checks, design release, and the KP2a empty-shell precheck shell: reads case files, writes one `ZUNFT_STUB` stub per function, runs it through `exam.check`; rules in `precheck_core` (#30) | Prompt 檢查、設計放行、KP2a 空殼預檢的外殼：讀題目檔、每個函式寫一個空殼交給 exam 考；規則在 `precheck_core` | `關鍵點.py`, `kp_build.py`, `doctor.py` | core | rebuilt (#30) |
| **`zunft/pipeline/precheck_core.py`** (new, built with Zunft, #30) | Language-free precheck rules: case-file problems, runner results vs the stub marker | 不分語言的預檢規則 | `kp_precheck.py` | core | generated; rebuild from its spec, do not hand-edit |
| **`zunft/pipeline/go_case_program.py`** (new, built with Zunft, #30) | Go exam program: one `recover` per case; imports by Go's naming rules | Go 考試程式（每題 recover、import 照 Go 規則） | `exam.py` | core | generated; replaces `exam._go_program` |
| **`zunft/pipeline/c_case_program.py`** (new, built with Zunft, #30) | C exam program: `judge1_stub_reached()`, the two real case shapes, `#error` for any other shape | C 考試程式 | `exam.py` | core | generated; replaces `exam.c_case` / `c_program` |
| **`zunft/pipeline/ts_typecheck_program.py`** (new, built with Zunft, #30) | TypeScript file for `tsc --noEmit`: one literal call per case, typed expected values | 給 tsc 檢查的 TS 檔 | `exam.py` | core | generated |
| **`zunft/pipeline/python_param_types.py`** (new, built with Zunft, #30) | Parameters annotated with a type JSON cannot carry, read with `ast` | 用 ast 找 JSON 傳不進去的參數型別 | `kp_precheck.py` | core | generated |
| `kp_build.py` → **`zunft/pipeline/kp_build.py`** ✅ | KP3/KP4: post-build complexity reconciliation, rebuild detection, failure attribution | KP3/KP4：建置後複雜度對帳、是否要重建、失敗歸因 | `關鍵點.py` | core | move |
| `case_contract_check.py` → **`zunft/pipeline/case_contract_check.py`** ✅ | Checks test cases against the spec (dict keys, exception format) | 檢查測試案例和 spec 是否一致 | `kp_precheck.py` | core | move |
| `寫_architect_direct.py` → **`zunft/pipeline/architect_direct.py`** ✅ | Architect: packs context, 2 direct model calls, writes `design.md` + cases | Architect：打包上下文、直接呼叫模型兩次、寫出設計和測試案例 | `server.py` | core | moved |
| `arch_structured.py` → **`zunft/pipeline/arch_structured.py`** ✅ | Architect output schemas and `design.md` rendering | Architect 輸出格式與 `design.md` 產生 | `寫_architect_direct.py` | core | move |
| `design_patcher.py` → **`zunft/pipeline/design_patcher.py`** ✅ | Merges partial design updates (`architect --only`) | 合併局部設計更新 | `寫_architect_direct.py` | core | move |
| `audit_kp.py` → **`zunft/pipeline/audit_kp.py`** ✅ | KP2b: cold, read-only cross-document audit | KP2b：冷審核、只讀的跨文件審查 | `server.py` | core | move |
| `kp_audit_pack.py` → **`zunft/pipeline/kp_audit_pack.py`** ✅ | Builds audit prompts, parses PASS/FLAG verdicts | 組審核 prompt、解析 PASS/FLAG 結果 | `audit_kp.py` | core | move |
| `gemma12b_zone.py` → **`zunft/pipeline/gemma12b_zone.py`** ✅ | Starts/stops the local Gemma 4 12B Auditor on demand | 按需啟動、閒置關閉本機 Gemma 4 12B Auditor | `audit_kp.py` | core | move |
| `送.sh` → **`zunft/pipeline/send.sh`** ✅ | Sends one function card to the Builder, runs tests, records the run | 把一張函式卡送給 Builder、跑測試、記錄結果 | `server.py` | core | Phase 4: → `send.py` |
| `寫_code_direct.py` → **`zunft/pipeline/builder_direct.py`** ✅ | Builder: one direct model call per function, then `考.py` | Builder：每個函式一次直接呼叫模型，再交給 `考.py` | `送.sh` | core | moved |
| `direct_code_pack.py` → **`zunft/pipeline/direct_code_pack.py`** ✅ | Builds Builder messages, strips code fences, picks upstream signatures | 組 Builder 訊息、去掉程式碼框、挑上游函式簽名 | `寫_code_direct.py`, `kp_design.py` | core | move |
| `command_backend.py` → **`zunft/command_backend.py`** ✅ | Runs `mode = "command"` subscription CLIs in an empty temp dir | 在空暫存目錄執行訂閱制 CLI（`mode = "command"`） | `audit_kp.py`, `寫_*_direct.py`, `zunft_doctor.py` | core | move |
| `考.py` → **`zunft/pipeline/exam.py`** ✅ | Runs a function against its test cases inside the sandbox | 在沙箱裡拿測試案例考一個函式 | `送.sh`, `寫_code_direct.py`, `kp_*`, `server.py` | core | moved |
| `函式清單.py` → **`zunft/pipeline/function_list.py`** ✅ | Locks the function list of a unit; rejects silent renames | 鎖定單元的函式清單，擋下偷偷改名 | `送.sh`, `kp_*`, `server.py` | core | moved |
| `已有的函式.py` → **`zunft/pipeline/passed_functions.py`** ✅ | Supplies already-passed functions so a new one can call them | 提供已通過的函式，讓新函式可以呼叫 | `送.sh`, `考.py`, `kp_*`, `server.py` | core | moved |
| `看設計.py` → **`zunft/pipeline/design_mirror.py`** ✅ | "Mirror" printed to the Architect after `design.md` is written | Architect 寫完設計後印給它看的「鏡子」 | `server.py` | core | moved |
| `assemble_py.py` → **`zunft/pipeline/assemble_py.py`** ✅ | Assembles passed functions into the final module | 把通過的函式組成最終模組 | `server.py` | core | move |
| `cost_log.py` → **`zunft/cost_log.py`** ✅ | Token/cost ledger (`usage.jsonl`) and `zunft cost` | Token 與成本帳本、`zunft cost` | `server.py`, `audit_kp.py`, `寫_*_direct.py` | support | move |
| `harness_status.py` → **`zunft/harness_status.py`** ✅ | Pure logic: unit stages, error ownership, focus unit | 純邏輯：單元階段、錯誤歸屬、焦點單元 | `status_io.py` | support | move |
| `status_io.py` → **`zunft/status_io.py`** ✅ | Reads product/unit files and feeds `harness_status.py` | 讀產品與單元檔案，交給 `harness_status.py` | `server.py`, `board_server.py`, `zunft_doctor.py` | support | move |
| `board_server.py`, `board.html` → **`zunft/board/server.py`, `zunft/board/board.html`** ✅ | Zunft Board web server and UI | Zunft 看板的伺服器與網頁 | `server.py` | support | move |
| `zunft_config.py` → **`zunft/config.py`** ✅ | Loads `zunft.toml` + `ZUNFT_*` env vars | 讀 `zunft.toml` 和環境變數 | many / 很多 | support | move |
| `zunft_paths.py` → **`zunft/paths.py`** ✅ | Resolves English/Chinese project file names | 解析中英文專案檔名 | many / 很多 | support | move |
| `zunft_doctor.py`, `zunft_init.py`, `zunft_rules.py` → **`zunft/doctor.py`, `zunft/init_product.py`, `zunft/rules.py`** ✅ | `doctor`, `init-product/unit`, `rules` commands | `doctor`、`init-*`、`rules` 指令 | `server.py` | support | move |

## `tools/judge1/core/` → `zunft/sandbox/` + `zunft/metrics/` ✅ — sandbox and measurement / 沙箱與測量

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `入口.py` → **`zunft/sandbox/agent_entry.py`** | Sandboxed `execute_bash` for running code (no network, no home dir) | 沙箱化的 `execute_bash`（無網路、看不到家目錄） | `考.py` | core *(marked 臨時)* | moved |
| `箱子.py` → **`zunft/sandbox/box.py`** | Builds the working "box" where code actually runs | 建立程式實際執行的「工作箱」 | `入口.py` | core *(marked 臨時)* | moved |
| `箱子_inner.py` → **`zunft/sandbox/box_inner.py`** | The half that runs inside the box: loads code, runs inputs | 在工作箱裡執行的那一半 | `箱子.py` | core *(marked 臨時)* | moved |
| `簡單分數.py` → **`zunft/metrics/complexity.py`** | Measures complexity (ruff C901), nesting, length | 量複雜度（ruff C901）、巢狀、行數 | `kp_*`, `server.py`, `fact_report.py` | core | moved |
| `拿掉註解.py` → **`zunft/metrics/strip_comments.py`** | Strips `#` comments without touching anything else | 只拿掉 `#` 註解，其他不動 | `簡單分數.py`, `plan_check.py` | core | moved |
| `外面.py` → **`zunft/data_dir.py`** | Returns the data directory outside the harness | 回答 harness 外面的資料夾在哪 | many / 很多 | core | moved; still reads an existing `tools/judge1/core/外面.json` |
| `plan_check.py`, `方法庫/計畫目錄.json` → **`zunft/metrics/plan_check.py`, `zunft/metrics/method_library/`** | Checks whether a function follows a known "plan" pattern | 檢查函式有沒有照已知的寫法模式 | `fact_report.py`, `箱子_inner.py` | experimental | moved; decide later |
| `問句落點.py` → **`zunft/metrics/question_trace.py`** | Counts the local model's self-questions per prompt word | 統計本機模型自問句提到 prompt 的哪些字 | `fact_report.py` | experimental | moved; decide later |

## `tools/product_guard/`

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `guard.py` → **`zunft/guard/guard.py`** ✅ | Git guard: tracks accepted changes by commit and staged tree | Git 防護：依 commit 與暫存樹追蹤已接受的變更 | `server.py`, `status_io.py`, `zunft_init.py` | core | moved; old-path shim removed in Phase 3 (`zunft init-product` repoints old hooks) |
| `gitconfig` → **`zunft/guard/gitconfig`** ✅ | Example config-based hook for Git 2.54+ | Git 2.54+ 的設定式 hook 範例 | — | support | move |

## `tools/scout_bench/` → `zunft/scout/` ✅

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `scout.py` → **`zunft/scout/scout.py`** | `zunft scout`: local helper that finds code pointers for a question | `zunft scout`：本機探路，回答問題相關的程式位置 | `server.py` | support | moved |
| `compressor.py` → **`zunft/scout/compressor.py`** | `zunft compress`: ≤3 KB handoff card from AST hotspots | `zunft compress`：產生 ≤3 KB 交接卡 | `server.py` | support | move |
| `gate.py` → **`zunft/scout/gate.py`** | `zunft gate`: filters large failure logs, first-pass diff review | `zunft gate`：過濾大型失敗日誌、初審 diff | `server.py` | support | move |
| `prompt.py`, `cases.py`, `run_bench.py`, `gate_bench.py` → **`zunft/scout/`** | Scout/Gate prompts and blind benchmarks | Scout/Gate 的 prompt 與盲測 | `scout.py`, `gate.py` | experimental | moved; decide later |

## Known loose ends / 已知的待處理項目

- `zunft scout` / `compress` / `gate` crash on load: `zunft/scout/scout.py` uses `os` without importing it (since commit 17d4efb, before #15). Fixed in a separate PR.
- `zunft scout`、`compress`、`gate` 一載入就崩潰：`scout.py` 用了 `os` 卻沒 import（#15 之前的 17d4efb 引入）。另開 PR 修。

- `箱子.run_full()` / `箱子_inner.py` are not called by the current pipeline (`入口.py` only borrows `SECRET` and `hide_args` from `箱子.py`). Candidate for removal once confirmed.
- `箱子.run_full()` 和 `箱子_inner.py` 目前產線沒有呼叫（`入口.py` 只借用 `箱子.py` 的 `SECRET`、`hide_args`）。確認後可刪。
- Default llama-server path still uses the author's build folder name (`~/llama-build/inkling-2card/...`) in `送.sh`, `gemma12b_zone.py` and `scout.py`; override with `ZUNFT_LLAMA_BIN` or `zunft.toml`. To become a plain config value.
- `送.sh`、`gemma12b_zone.py`、`scout.py` 的 llama-server 預設路徑仍是作者的編譯資料夾名稱，可用 `ZUNFT_LLAMA_BIN` 或 `zunft.toml` 覆寫；之後改成單純的設定值。
- `送.sh` keeps the optional GPU booking table (`ZUNFT_SCHEDULE_FILE`, author's own); skipped when the file does not exist.
- `送.sh` 保留作者自用的 GPU 使用表（`ZUNFT_SCHEDULE_FILE`），檔案不存在就略過。
