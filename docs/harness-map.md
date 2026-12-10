# Harness Map / Harness 地圖

> One line per file in `tools/`: what it does, who uses it, and what the refactor ([#15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)) will do with it.
> `tools/` 底下每個檔案一行：做什麼、誰在用、重構時會怎麼處理。
>
> "Used by" comes from a static scan of imports and script names. Product code is disposable; **this harness is not**, so this map is meant to be read.
> 「被誰使用」是靜態掃描 import 和腳本檔名的結果。產品程式碼可以丟，**harness 不能丟**，所以這份地圖是要讓人讀懂的。

**Status / 狀態**
- **core**: on the main KP1→KP4 path / 主要產線上
- **support**: CLI, config, board, reports / CLI、設定、看板、報告
- **experimental**: research tools the code itself marks as 臨時 (temporary) / 程式自己標註為「臨時」的研究工具
- **legacy**: to be removed in Phase 1 (owner confirmed) / 第 1 階段刪除（已確認）

## How a unit flows through the files / 一個單元怎麼流過這些檔案

```
zunft (CLI) ─► server.py ─┬─ check-prep   ─► 關鍵點.py ─► kp_prep.py            (KP1)
                          ├─ architect    ─► 寫_architect_direct.py              (Architect)
                          ├─ check-design ─► 關鍵點.py ─► kp_design.py / kp_precheck.py  (KP2a)
                          ├─ audit        ─► audit_kp.py ─► kp_audit_pack.py     (KP2b)
                          ├─ build-unit   ─► 送.sh ─► 寫_code_direct.py ─► 考.py ─► core/入口.py ─► core/箱子.py  (KP3)
                          └─ build        ─► kp_build.py, assemble_py.py, product_guard/guard.py  (KP4)
```

## `tools/cli/`

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `bin/zunft` | Command-line entry: lists commands, prints help, dispatches to `server.py` | 命令列入口：列出指令、印說明、轉給 `server.py` | `zunft_entry.py` | support | Phase 3: becomes `zunft.cli.main` |
| `bin/harness` | Older name for the same CLI | 同一個 CLI 的舊名字 | — | support | Phase 3: decide keep/remove |
| `server.py` | Registry of every command (`TOOLS`) and their implementations; also an MCP server | 所有指令的登記表（`TOOLS`）與實作；也是 MCP server | `bin/zunft` | core | Phase 2: split into `zunft.cli` |
| `fact_report.py` | Assembles the factual report for one Builder run (`zunft report`) | 把一場 Builder 執行的事實整理成報告 | `server.py` | support | move |
| `test_*.py` | CLI contract tests, report tests, **harness smoke tests** | CLI 契約測試、報告測試、**harness 冒煙測試** | CI | test | move with code |

## `tools/judge1/` — pipeline / 產線

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `關鍵點.py` | Thin facade over the four keypoint modules | 四道關卡模組的薄門面 | `server.py`, `送.sh`, `audit_kp.py`, `guard.py` … | core | → `pipeline/keypoints.py` |
| `kp_prep.py` | KP1: reads mode, structure map, words, acceptance; checks readiness | KP1：讀模式、結構圖、原話、驗收，檢查施工準備 | `關鍵點.py`, `kp_*`, `status_io.py` | core | move |
| `kp_design.py` | KP2a: parses `design.md`, complexity thresholds, compiles prompts | KP2a：解析 `design.md`、複雜度門檻、編譯 prompt | `關鍵點.py`, `kp_build.py`, `kp_precheck.py` | core | move |
| `kp_precheck.py` | KP2b-side prompt checks, empty-shell precheck in 3 languages, design release | Prompt 檢查、三語言空殼預檢、設計放行 | `關鍵點.py`, `kp_build.py` | core | move |
| `kp_build.py` | KP3/KP4: post-build complexity reconciliation, rebuild detection, failure attribution | KP3/KP4：建置後複雜度對帳、是否要重建、失敗歸因 | `關鍵點.py` | core | move |
| `case_contract_check.py` | Checks test cases against the spec (dict keys, exception format) | 檢查測試案例和 spec 是否一致 | `kp_precheck.py` | core | move |
| `寫_architect_direct.py` | Architect: packs context, 2 direct model calls, writes `design.md` + cases | Architect：打包上下文、直接呼叫模型兩次、寫出設計和測試案例 | `server.py` | core | → `pipeline/architect_direct.py`; drop Inkling/Flint backends |
| `arch_structured.py` | Architect output schemas and `design.md` rendering | Architect 輸出格式與 `design.md` 產生 | `寫_architect_direct.py` | core | move |
| `design_patcher.py` | Merges partial design updates (`architect --only`) | 合併局部設計更新 | `寫_architect_direct.py` | core | move |
| `audit_kp.py` | KP2b: cold, read-only cross-document audit | KP2b：冷審核、只讀的跨文件審查 | `server.py` | core | move |
| `kp_audit_pack.py` | Builds audit prompts, parses PASS/FLAG verdicts | 組審核 prompt、解析 PASS/FLAG 結果 | `audit_kp.py` | core | move |
| `gemma12b_zone.py` | Starts/stops the local Gemma 4 12B Auditor on demand | 按需啟動、閒置關閉本機 Gemma 4 12B Auditor | `audit_kp.py` | core | move |
| `送.sh` | Sends one function card to the Builder, runs tests, records the run | 把一張函式卡送給 Builder、跑測試、記錄結果 | `server.py` | core | Phase 1: drop legacy runners; Phase 4: → `pipeline/send.py` |
| `寫_code_direct.py` | Builder: one direct model call per function, then `考.py` | Builder：每個函式一次直接呼叫模型，再交給 `考.py` | `送.sh` | core | → `pipeline/builder_direct.py`; drop Inkling/Flint |
| `direct_code_pack.py` | Builds Builder messages, strips code fences, picks upstream signatures | 組 Builder 訊息、去掉程式碼框、挑上游函式簽名 | `寫_code_direct.py`, `kp_design.py` | core | move |
| `command_backend.py` | Runs `mode = "command"` subscription CLIs in an empty temp dir | 在空暫存目錄執行訂閱制 CLI（`mode = "command"`） | `audit_kp.py`, `寫_*_direct.py`, `zunft_doctor.py` | core | move |
| `考.py` | Runs a function against its test cases inside the sandbox | 在沙箱裡拿測試案例考一個函式 | `送.sh`, `寫_code_direct.py`, `kp_*`, `server.py` | core | → `pipeline/exam.py` |
| `函式清單.py` | Locks the function list of a unit; rejects silent renames | 鎖定單元的函式清單，擋下偷偷改名 | `送.sh`, `kp_*`, `server.py` | core | → `pipeline/function_list.py` |
| `已有的函式.py` | Supplies already-passed functions so a new one can call them | 提供已通過的函式，讓新函式可以呼叫 | `送.sh`, `考.py`, `kp_*`, `server.py` | core | → `pipeline/passed_functions.py` |
| `看設計.py` | "Mirror" printed to the Architect after `design.md` is written | Architect 寫完設計後印給它看的「鏡子」 | `server.py` | core | → `pipeline/design_mirror.py` |
| `assemble_py.py` | Assembles passed functions into the final module | 把通過的函式組成最終模組 | `server.py` | core | move |
| `cost_log.py` | Token/cost ledger (`usage.jsonl`) and `zunft cost` | Token 與成本帳本、`zunft cost` | `server.py`, `audit_kp.py`, `寫_*_direct.py` | support | move |
| `harness_status.py` | Pure logic: unit stages, error ownership, focus unit | 純邏輯：單元階段、錯誤歸屬、焦點單元 | `status_io.py` | support | move |
| `status_io.py` | Reads product/unit files and feeds `harness_status.py` | 讀產品與單元檔案，交給 `harness_status.py` | `server.py`, `board_server.py`, `zunft_doctor.py` | support | move |
| `board_server.py`, `board.html` | Zunft Board web server and UI | Zunft 看板的伺服器與網頁 | `server.py` | support | move |
| `zunft_config.py` | Loads `zunft.toml` + `ZUNFT_*` env vars | 讀 `zunft.toml` 和環境變數 | many / 很多 | support | move |
| `zunft_paths.py` | Resolves English/Chinese project file names | 解析中英文專案檔名 | many / 很多 | support | move |
| `zunft_doctor.py`, `zunft_init.py`, `zunft_rules.py` | `doctor`, `init-product/unit`, `rules` commands | `doctor`、`init-*`、`rules` 指令 | `server.py` | support | move |
| `工人設定.json`, `工人_mcp.json` | Worker hook/MCP config for the old dsh flow | 舊 dsh 流程的工人設定 | — | legacy | Phase 1: verify, then remove |
| `寫_deepseek.py` | Builder through dsh (DeepSeek in dsh headless) | 透過 dsh 的 Builder | `送.sh` | legacy | Phase 1: remove (dsh dropped) |
| `寫_architect_dsh.py` | Architect through dsh | 透過 dsh 的 Architect | — | legacy | Phase 1: remove |
| `dsh_*.patch.yml` (5) | dsh adapters for DeepSeek / Gemma / Inkling / worker | dsh 的各模型設定 | `寫_deepseek.py`, `寫_architect_dsh.py` | legacy | Phase 1: remove |
| `重放.py`, `重放.json` | Replays old dsh runs against today's environment | 用今天的環境重播舊的 dsh 執行 | — | legacy | Phase 1: remove |

## `tools/judge1/core/` — sandbox and measurement / 沙箱與測量

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `入口.py` | Sandboxed `execute_bash` for running code (no network, no home dir) | 沙箱化的 `execute_bash`（無網路、看不到家目錄） | `考.py` | core *(marked 臨時)* | → `sandbox/agent_entry.py` |
| `箱子.py` | Builds the working "box" where code actually runs | 建立程式實際執行的「工作箱」 | `入口.py` | core *(marked 臨時)* | → `sandbox/box.py` |
| `箱子_inner.py` | The half that runs inside the box: loads code, runs inputs | 在工作箱裡執行的那一半 | `箱子.py` | core *(marked 臨時)* | → `sandbox/box_inner.py`; Phase 1: drop legacy `實驗/` envs |
| `簡單分數.py` | Measures complexity (ruff C901), nesting, length | 量複雜度（ruff C901）、巢狀、行數 | `kp_*`, `server.py`, `fact_report.py` | core | → `sandbox/complexity.py` |
| `拿掉註解.py` | Strips `#` comments without touching anything else | 只拿掉 `#` 註解，其他不動 | `簡單分數.py`, `plan_check.py` | core | → `sandbox/strip_comments.py` |
| `外面.py` | Returns the data directory outside the harness | 回答 harness 外面的資料夾在哪 | many / 很多 | core | → `sandbox/data_dir.py` |
| `plan_check.py`, `方法庫/計畫目錄.json` | Checks whether a function follows a known "plan" pattern | 檢查函式有沒有照已知的寫法模式 | `fact_report.py`, `箱子_inner.py` | experimental | move; decide later |
| `問句落點.py` | Counts the local model's self-questions per prompt word | 統計本機模型自問句提到 prompt 的哪些字 | `fact_report.py` | experimental | move; decide later |

## `tools/product_guard/`

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `guard.py` | Git guard: tracks accepted changes by commit and staged tree | Git 防護：依 commit 與暫存樹追蹤已接受的變更 | `server.py`, `status_io.py`, `zunft_init.py` | core | → `zunft/guard/` |
| `gitconfig` | Example config-based hook for Git 2.54+ | Git 2.54+ 的設定式 hook 範例 | — | support | move |

## `tools/scout_bench/`

| File | What it does | 做什麼 | Used by | Status | Refactor |
|---|---|---|---|---|---|
| `scout.py` | `zunft scout`: local helper that finds code pointers for a question | `zunft scout`：本機探路，回答問題相關的程式位置 | `server.py` | support | → `zunft/scout/` |
| `compressor.py` | `zunft compress`: ≤3 KB handoff card from AST hotspots | `zunft compress`：產生 ≤3 KB 交接卡 | `server.py` | support | move |
| `gate.py` | `zunft gate`: filters large failure logs, first-pass diff review | `zunft gate`：過濾大型失敗日誌、初審 diff | `server.py` | support | move |
| `prompt.py`, `cases.py`, `run_bench.py`, `gate_bench.py` | Scout/Gate prompts and blind benchmarks | Scout/Gate 的 prompt 與盲測 | `scout.py`, `gate.py` | experimental | move; decide later |

## Known loose ends / 已知的待處理項目

- `箱子_inner.py` imports six modules that are not in this repo (`pack_format`, `question_producer`, `condition_label`, `md_hook`, `bolt_lines`, `系統檢查`). They belong to old experiments in the author's `實驗/` folder and are only reached if a case file names that environment. Listed in `tools/cli/test_harness_smoke.py` as known legacy; removed in Phase 1.
- `箱子_inner.py` 引用了六個不在 repo 裡的模組，來自作者舊的 `實驗/` 資料夾，只有測試案例指定那個環境時才會用到。已在冒煙測試中列為已知舊程式，第 1 階段刪除。
- `送.sh` still contains paths specific to the author's machine (`~/harness/judge/實驗/連做.sh`, `~/Projects/SCHEDULE-li-dev.md`, llama/inkling builds). The default `direct` runner does not use them.
- `送.sh` 仍有作者電腦專用的路徑；預設的 `direct` 模式用不到它們。
