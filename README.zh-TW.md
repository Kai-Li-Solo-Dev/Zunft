# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> [English](README.md) | **繁體中文**

> **Zunft**（德文：工藝行會；古高地德語 `zumft` —— 紀律、法度、合乎規範的秩序）
> 一套**紀律化、失敗即停（Fail-Closed）的 AI 工程產線框架**，專為做出「三個月後依然改得動」的可維護軟體而設計。

市面上絕大多數 AI 寫碼工具都在追求速度與 Vibe Coding 展示效果。**Zunft 刻意走完全相反的路**：慢工、高思考、在架構邊界要求人類介入，並且在每一個關鍵點（Keypoint）嚴格把關，確保產出的軟體長期可維護。

Zunft 運作在你既有的 AI 開發代理**底層**（Claude Code、Antigravity、Cursor、Codex、OpenCode 皆可）。它只強制執行確定性門禁（`KP1 → KP4`）、角色分權與可設定的 Git 防護（`product_guard`），**絕不綁死你的軟體架構**。

**Zunft 不取代工程判斷，而是把判斷固定下來，讓 AI 沒辦法繞過去。**

---

## 真實範例（全雲端 vs. 混合本機）

用 Zunft 端到端做出來的真實日常工具——包含參考成熟專案寫出的 `structure_map.md`、`design.md`、`cases_*.json` 與 `KP2b` 審核報告。完整說明見 **[`examples/`](examples/README.md)**：

| 範例專案 | 對標專案 | 模式 | 驗證通過的核心（零手寫修改） | 管線 API 成本* |
|---|---|---|---|---|
| **[`examples/focus-log/`](examples/focus-log/)** — 開發者專注計時與工作誌（Python + 本機網頁介面） | Timewarrior | **混合本機** | 5/5 函式（`core/timeline_core.py`） | **\$0.0041**（本機 12B/4B LoRA \$0） |
| **[`examples/bill-split/`](examples/bill-split/)** — 團體分帳與結算器（TypeScript，Node.js 原生 `.ts`） | Splitwise / Spliit | **全雲端（0 顯卡）** | 3/3 函式（`core/split_core.ts`） | **~\$0.006** |
| **[`examples/env-lint/`](examples/env-lint/)** — `.env` 重複鍵與差異檢查器（Go） | dotenv-linter | **全雲端（0 顯卡）** | 3/3 函式（`core/env_core.go`） | **~\$0.006** |
| **[`examples/semver-check/`](examples/semver-check/)** — SemVer `^` 範圍版本比對器（Rust） | dtolnay/semver | **全雲端（0 顯卡）** | 3/3 函式（`core/semver_core.rs`） | **~\$0.006** |

*\*「管線 API 成本」僅計算 Zunft 底層 `KP1 → KP4` 角色槽（Architect / Auditor / Builder）的 API 費用；不含你原本使用的主控端 Lead/Maintainer 代理會話（例如 Gemini、Claude Code 或 Codex），一個乾淨的 3–5 函式單元估算約耗用 **~20k–50k total tokens（約 15–25 次工具呼叫）**，且零 token 花在手寫核心單元碼。*

**基準測試對象**：`sub-ledger`、`log-pulse` 和 `mini-tokei` 也放在 `examples/` 底下，但它們是拿來跟一般 AI 代理正面比較的對象，不是展示用範例。比較結果（包括 Zunft 輸掉的地方）都在 **[`benchmarks/`](benchmarks/)**（`mini-tokei` 進行中）。

---

## 為什麼需要 Zunft：第一性原理

主流圈子多半在賭：更大的模型、更長的上下文、更多的算力終將帶來「零幻覺、無限上下文、零衰減」。**Zunft 從更務實保守的工程前提切入——單靠堆大模型，無法繞過現有系統的結構限制：**

1. **「後工業語料」只有成品，沒有思考過程**：公開語料（論文、教科書、合併後的程式碼）把所有猶豫、試錯與宏微校準的痕跡全擦掉了。模型學會了「完美長什麼樣」，卻沒學過「資訊不全時怎麼一步步想出來」。
2. **靜態權重把知識儲存與推理混在一起**：現有 Transformer 把海量靜態知識塞進固定權重，上下文一拉長，注意力在數學上必然稀釋。逼同一個視窗同時扛住整個專案記憶與局部精準判斷，兩頭都會退化。
3. **Zunft 在模型「外部」補上缺的那一半**：
   - **外部確定性記憶與門禁**：專案狀態、規格契約、修改邊界全部交給 Git、`structure_map.md`、`product_guard` 與 `KP1 → KP4`。
   - **純粹的思考迴圈執行器**：每個模型槽只拿極窄的任務視窗，讓受過古典思辨訓練的小模型（4B Code Builder、12B Cold Auditor）在嚴格紀律下也能發揮極高純度的判斷力。

完整訓練哲學、失敗案例與實作 Q&A 見 **[`docs/lora-data-concept.zh-TW.md`](docs/lora-data-concept.zh-TW.md)** 與 **[`docs/cpt-authoring-template.zh-TW.md`](docs/cpt-authoring-template.zh-TW.md)**。

---

## Zunft 能做什麼、不能做什麼

Zunft 是工具。做出來的產品好不好，仍然取決於使用的人：產品怎麼切、每個單元該做什麼、哪些取捨可以接受。這些決定 Zunft 沒辦法替你做。

它改變的是「你的判斷如何落實到程式碼」：

- **拉高下限**：`product_guard` 擋下未經驗證的改動，Builder 看不到用來評分的測試，冷啟動的 Auditor 會在寫程式之前檢查文件有沒有互相矛盾。就算經驗普通，也很難做出一團亂的程式碼。
- **放大上限**：有經驗的工程師把判斷寫進 `structure_map.md`、規格和 `zunft rules`，Zunft 讓每個 AI 角色每一次都照著做，不會走偏。

簡單說：`structure_map.md` 寫得弱，得到的是測試完整但設計弱的產品；寫得好，得到的是設計好、而且長期改得動的產品。

---

## Zunft 的正確用法：結構圖才是原始碼，程式碼可以丟掉

做產品不是從點子直接走到程式碼，中間有很長一段反覆出原型的過程，而 AI 輔助的專案通常就是在這一段走歪的：AI 想把東西做到「完美」，一路上誤會你的意思，然後一層一層往上疊。最難的不是修正偏差，而是**發現**偏差。

Zunft 就是為這段中間過程設計的，而且前提是有一個會思考的人參與其中：

1. **先看清全貌。** Maintainer 執行 `structure-map` skill：研究真實的參考產品、畫出目前的結構，再把兩者並排比較。
2. **質疑這張結構圖。** 你會追問：「為什麼不同的參考專案，結構差這麼多？哪些部分才真的符合我的需求？」Maintainer 比較這些差異，提出更好的整體結構。
3. **讓關卡把問題浮上來。** 一旦有東西偏了，它會出現在 KP 關卡、審查報告或最後的成品裡，而不是藏在越來越大的程式碼中，等你自己去挖。
4. **把程式碼丟掉，從頭重建。** 結構不對時，就修改 `structure_map.md` 和規格，刪掉產生出來的程式碼，從頭重建。因為每個單元都是根據結構圖和規格建出來的，重建既便宜又可重複，而且重建出來的產品通常更好。

在 Zunft 裡，**`structure_map.md` 和規格才是真正的原始碼，產生出來的程式碼只是可以隨時丟掉的建置產物。** Zunft 是給會思考的人用的工具，不是自動駕駛。

> **為什麼會有 Zunft（作者的經驗）：** 這個 harness 的第一版，本身就是在沒有任何 harness 的情況下，用商業 AI 助手做出來的。它變得太複雜，連基本功能都失敗，我再也控制不了它：AI 一再抓錯重點，而我常常連它偏了都看不出來。Zunft 是後來以關卡和結構圖為核心，從頭重寫的。只有在你能清楚說出自己要什麼的時候，重建才行得通，而結構圖就是寫下這件事的地方。

目前的 [`benchmarks/`](benchmarks/) 測的都是沒有人參與、一次做完的情況，所以只測到這套流程的一部分。上面這個重建循環才是重點，也是最難公平測量的部分。

---

## 核心架構：角色分權（Separation of Powers）

每個角色都透過一道確定性的關卡交接。關卡沒過，流程就停下來，把工作退回上游（虛線箭頭），而不是讓下一個角色自己想辦法繞過去。

```mermaid
flowchart TD
  H["👤 人類（Owner）<br/>產品方向 · 最終驗收"]
  M["Maintainer<br/>structure-map · spec.md"]
  KP1{{"KP1 · check-prep<br/>結構圖 · 規格 · 驗收檔"}}
  A["Architect<br/>design.md + cases_*.json"]
  KP2a{{"KP2a · check-design<br/>需求覆蓋 · 函式清單鎖定"}}
  KP2b{{"KP2b · audit<br/>冷啟動 Auditor · 無對話歷史"}}
  B["Builder<br/>一次只寫一個函式<br/>看不到 cases_*.json"]
  KP3{{"KP3 · 在沙盒裡跑 cases<br/>第一次失敗就停"}}
  KP4{{"KP4 · build + product_guard<br/>組裝 · manifest · Git hook"}}
  P["✅ 通過驗證的產品"]

  H --> M --> KP1 -->|通過| A --> KP2a -->|通過| KP2b -->|PASS| B --> KP3 -->|全部通過| KP4 -->|通過| P
  KP1 -.->|擋下| M
  KP2a -.->|擋下| A
  KP2b -.->|FLAG| M
  KP3 -.->|停止 · 歸因交回上游| A
  KP4 -.->|擋下| M
```

| 角色 | 職責 | 對應模型槽 |
|---|---|---|
| **人類（Owner）** | 產品方向、Level 5 關鍵拍板、最終驗收 | 你本人 |
| **Lead / Maintainer** | 透過 `zunft` CLI 調度流程與結構對照；**禁止手寫底層產品單元碼** | 你常用的商業 AI Agent |
| **Architect** | 將白話規格拆解成 `design.md`、單函式規格卡與測試案例 | `[models.architect]` |
| **Auditor（KP2b）** | **獨立冷血跨文件審查（無對話歷史）**，開寫前抓出規格漂移與反例缺口 | `[models.auditor]` |
| **Builder（KP3）** | **零工具迴圈、盲測（看不到 `cases_*.json`）、第 1 次失敗立刻停手** —— 每次只照卡實作 1 個小函式，出錯把歸因交回上游 | `[models.builder]` |
| **Scout / Gate** | 掃描程式碼熱點、壓縮 `<=3KB` 交接卡、過濾大坨失敗測試 log | `[models.scout]` |

所有模型槽皆支援**標準 OpenAI 相容 HTTP** 或 **訂閱 CLI 指令模式（`mode = "command"`）**：
- **標準模式（全雲端，0 顯卡）**：4 個槽全指向任何 OpenAI 相容 API（DeepSeek、OpenRouter、OpenAI 等）。底層單一單元管線成本通常僅約 **\$0.04–\$0.07 USD**。
- **訂閱 CLI 指令模式（免 API Key）**：在 `zunft.toml` 設定 `mode = "command"` 與 `command = ["claude", "-p", "--tools", ""]`（或 Codex／Gemini CLI 非互動禁工具旗標，見 `zunft.toml.example`）。Zunft 透過 `stdin` 餵入提示、在全新空暫存目錄內執行（`shell=False`）確保 Builder 盲測隔離、再讀取 `stdout`。*（提醒：自動化呼叫前請自行確認各家訂閱方案的使用條款與額度限制。）*
- **混合本機模式（選配）**：將 `auditor`（如本機 **Gemma 4 12B CPT-LoRA**）與 `builder`（如本機 **Gemma 4 E4B CPT-LoRA**）切換至本機 `llama-server`，達成 \$0 邊際執行成本與完全離線自主。

### 作者平常本機完整配置（我自己實際每天跑的組合）

Zunft 不需要昂貴的伺服器顯卡。我自己的日常混合配置跑在一台很普通的消費級 Linux 桌機上：

- **硬體規格**：**AMD Ryzen 5 3500X**（6 核心）、**32 GB RAM**、**NVIDIA RTX 3060（12 GB VRAM）＋ RTX 2060（6 GB VRAM）**（兩張舊消費級顯卡共 18 GB VRAM）、**Linux（Omarchy / Arch-based）**。

| 角色 | 我平常跑的模型 | 執行位置 | 邊際費用 |
|---|---|---|---|
| **Lead / Maintainer** | **Gemini 4 Neon**（Antigravity CLI） | 雲端訂閱 | 訂閱制 |
| **Architect（KP2a）** | **DeepSeek V4.1 1017**（`deepseek/deepseek-v4.1-flash-1017`） | 雲端 API（OpenRouter） | 約 \$0.004–\$0.01／單元 |
| **Cold Auditor（KP2b）** | **Gemma 4 12B CPT-LoRA**（`Q4_K_M`） | 本機 **RTX 3060（12 GB）** `llama-server`（隨叫隨起、閒置 5 分鐘自動卸載） | **\$0** |
| **Code Builder（KP3）** | **Gemma 4 E4B CPT-LoRA**（`Q4_K_M`） | 本機 **RTX 2060（6 GB）** `llama-server` | **\$0** |
| **Builder 備援** | **DeepSeek V4.1 1017**（`deepseek/deepseek-v4.1-flash-1017`） | 雲端 API（複雜單元備援，或全雲端 benchmark 時使用） | 幾美分／場 |
| **Scout / Gate** | 本機 **Gemma 4 12B**（或 DeepSeek） | 本機 RTX 3060／雲端 | **\$0** |

*（註：`bill-split`、`env-lint`、`semver-check`、`local-vault` 等全雲端範例與 benchmark 刻意關掉本機顯卡，讓沒有顯卡的開發者也能用 API Key 完整重現。）*

### 各角色推薦模型預設（把預算花在刀口上）

| 角色 | 推薦配置 | 為什麼（以及哪裡**不需要**燒旗艦模型） |
|---|---|---|
| **Lead / Maintainer** | 旗艦長視窗模型（如 **Gemini**、Claude、GPT） | 強長上下文理解、低瞎編、且過度自信容易被人類及時看穿 —— 最適合帶你做 `structure-map` 對照與 CLI 調度，**絕不浪費 token 手寫底層單元碼** |
| **Architect** | 高性價比強推理 API（如 **DeepSeek**） | 需要乾淨的介面拆解與測資設計，不需要扛冗長對話歷史 |
| **Auditor（KP2b）** | 本機 **Gemma 4 12B CPT-LoRA**（或獨立雲端模型） | 重點是**冷啟動、零歷史上下文**；不需要旗艦大模型 |
| **Builder（KP3）** | 本機 **Gemma 4 E4B CPT-LoRA**（或 DeepSeek 備援） | 極窄視窗單函式盲測直出；**完全不需要旗艦模型** |
| **Scout / Gate** | 本機 12B 或平價高速雲端模型 | 機械式 AST 壓縮與失敗 log 過濾，讓 Maintainer 上下文保持精瘦 |

> **作者個人選型體感筆記 *(YMMV)***：
> 選 Maintainer 模型時，跑分其實不如「**當它出錯時，人類能不能第一時間看穿**」來得重要：
> - **Gemini** *(作者預設)*：長上下文穩、低瞎編，就算偶爾過度自信也很透明，人類一眼就能拉回正軌。
> - **Claude**：能力極強、說理極順，但內建很強的「它認為怎樣才正確」傾向，有時會悄悄把設計帶往與人類原意不同的方向，且因為聽起來太合理而較難早期察覺。
> - **GPT**：通用流程很強，但在我實測嚴格分權的 Harness 時，較容易認定「這樣就夠了」、越界替下游做事或沒有清楚暴露靜默失敗。
>
> 所有槽位完全不綁定任何廠商 —— 請挑你最讀得懂其錯誤模式的模型。

---

## 5 分鐘全雲端快速上手（0 GPU）

### 1. 安裝與設定

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft
cd zunft
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 複製設定檔範本並設定 API Key
mkdir -p ~/.config/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml
export DEEPSEEK_API_KEY="sk-your-key"
mkdir -p ~/.local/share/zunft
```

### 2. 一鍵環境健檢與語系切換

```bash
zunft doctor
```

CLI 與網頁看板支援全雙語同步切換（非中文系統預設 `en`，中文系統預設 `zh-TW`）：

```bash
zunft lang          # 列出可選語言
zunft lang zh-TW    # 繁體中文
zunft lang en       # English
```

### 3. 建立第一個產品與單元（直接走完 KP1 → KP4）

```bash
# 建立產品骨架（結構圖、驗收檔、AGENTS.md 與 product_guard Git hook）
zunft init-product ./my-app

# 建立標準單元（開箱不改一字即可過 KP1）
zunft init-unit ./my-app/units/core_unit

# 依序走過 4 道關鍵點門禁
zunft check-prep   ./my-app/units/core_unit
zunft architect    ./my-app/units/core_unit
zunft check-design ./my-app/units/core_unit
zunft audit        ./my-app/units/core_unit
zunft build-unit   ./my-app/units/core_unit
zunft build        ./my-app/units/core_unit
```

*(註：完全向下相容中文專案結構 `結構圖.md`、`產品驗收.json`、`py工作/`、`原話.md`、`設計.md`。)*

---

## 可設定的紀律層級（`zunft rules`）

Zunft **不規定**你要寫 MVC、Clean Architecture、CLI、遊戲還是嵌入式系統；你只要在專案的 `zunft.toml` 宣告各路徑的**變動嚴格度**：

```toml
[guard]
strict = ["core/*.py"]      # 零寬限：動第 1 次就必須過驗證
guarded_limit = 3           # 熔斷層：未驗證修改超過 3 次即 [BLOCK]（原廠預設 3）
shell = ["cli.py"]          # 薄 I/O 外殼路徑
sandbox = ["scratch/*"]     # 自由實驗區（zunft.toml 本身永不被忽略）
```

隨時透過 CLI 檢視、調整或一鍵回復原廠設定：

```bash
zunft rules ./my-app
zunft rules set strict "core/*.py" ./my-app
zunft rules set guarded_limit 2 ./my-app
zunft rules reset ./my-app   # 一鍵回復原廠預設
```

架構知識外包給可抽換範本：見 [`templates/structure-map/`](templates/structure-map/)（`cli-tool.md`、`core-and-shell.md`）。

---

## 跨平台看板與手機 Web App（`zunft board`）

> **Dogfooding 實證**：Zunft Board 的核心模組（`harness_status`）本身就是用 Zunft 端到端在約 1 小時內做出來的 —— **DeepSeek API 總花費僅 \$0.0645 USD**（7/7 函式在本機 4B Builder 盲測一次全過，邊際成本 \$0）。

單一零依賴網頁看板跨平台（Linux / macOS / Windows）監控所有產品、單元 6 關進度、錯誤歸屬（`ENV` / `MAINTAINER` / `ARCHITECT` / `GUARD`）與唯讀設計文件：

```bash
# 僅本機檢視（127.0.0.1:8765）
zunft board

# 開放手機透過區網或 Tailscale 連線
zunft board --lan --port 8765
```

**手機 PWA 3 步連線**：
1. 在開發機執行 `zunft board --lan --port 8765`。
2. 手機 Safari / Chrome 打開 `http://<區網或Tailscale-IP>:8765`。
3. 點 **分享 → 加入主畫面**，即可像原生 App 一樣隨時監看進度。

---

## 配套 LoRA 權重與訓練哲學

- **下載配套權重（僅含輕量 `.gguf` LoRA，不含底座）**：Hugging Face **[`Kai-li-dev/Zunft-Gemma4-CPT-LoRA`](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)**（含 `gemma4-e4b-cpt-lora-level1.gguf` 與 `gemma4-12b-cpt-lora-level12.gguf`）。
- 完整第一性原理、RunPod 訓練成本帳本、Inkling 失敗案例與實作 Q&A 見 **[`docs/lora-data-concept.zh-TW.md`](docs/lora-data-concept.zh-TW.md)** 與 **[`docs/cpt-authoring-template.zh-TW.md`](docs/cpt-authoring-template.zh-TW.md)**。

---

## 測試與公開穩定標準驗證

```bash
mkdir -p /tmp/zunft_test_data
ZUNFT_DATA_DIR=/tmp/zunft_test_data pytest -q tools/
ruff check --select F841,SIM115 tools/judge1 tools/cli tools/product_guard
bandit -r -lll tools/judge1 tools/cli tools/product_guard tools/scout_bench
```

---

## 授權條款（License）

- **個人開發者、接案者、小型企業與非商業組織**：依 [PolyForm Small Business License 1.0.0](LICENSE) **免費使用，包含做商業產品**。「小型企業」指前一個稅務年度員工加約聘人數少於 100 人，**且**總營收低於 100 萬美元（以 2019 年幣值計，依通膨調整）。
- **規模較大的企業**：提供平實的商業授權 —— 詳見 [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md)。
- **你的程式碼屬於你**：用 Zunft 產出的程式碼與其他成果歸你所有。Zunft 的授權只涵蓋 Zunft 本身，不涵蓋你用它做出來的軟體。
- **配套 LoRA 權重（v1）**：採 [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)，所有人皆可免費使用，包含商業用途（以 Gemma 4 為底座，Gemma 4 同樣採 [Apache 2.0](https://ai.google.dev/gemma/apache_2) 授權）。之後的權重版本會各自標明授權。

> **v0.2 路線圖說明**：所有使用者面向介面（CLI、Zunft Board、Skills、架構範本、文件與專案檔名）皆已英文原生並完整支援繁體中文；`tools/judge1/` 底層少數歷史內部 Python 模組名與註解列於 `v0.2` 漸進重構。
