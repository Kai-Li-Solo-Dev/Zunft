# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> [English](README.md) | **繁體中文**

**Zunft 是為了「人機協作」而生的 harness，不是為了自動化。它防止 AI 開發代理不知不覺偏離你的本意，並讓偏離及早浮現，讓你來得及喊停。**

你和你的 AI 代理（*Maintainer*）先講定產品「是什麼」：一份 `structure_map.md` 和幾份簡短的 spec。接著 Zunft 讓每個單元依序通過四道失敗即停（Fail-Closed）的關卡：設計、冷審核、盲建、驗證組裝。如果發現結構錯了，就修改結構圖，把生成的程式碼丟掉，重新建一次。

Claude Code、Cursor、Codex、Antigravity、OpenCode，或任何能執行 CLI 的代理都能用。可以全雲端執行（不需要 GPU），也可以搭配為它微調過的小型本機模型：作者自己訓練的 [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)，不是原版 Gemma。

### 快速導覽：文件與實證入口

| 想看什麼 | 直接點這裡 |
|---|---|
| **為什麼做 Zunft**（真實起源故事與誠實複雜度盤點） | [`docs/origin-story.md`](docs/origin-story.md) |
| **人機協作實戰案例與操作手冊**（Claude Code vs. Antigravity 並排對照、真實喊停與成本） | [`docs/case-studies/two-maintainers.md`](docs/case-studies/two-maintainers.md) · [`dogfood-precheck`](examples/dogfood-precheck/CASE_STUDY.md) · [`scope_core`](units/scope_core/CASE_STUDY.md) |
| **公開基準測試**（完整收錄 Zunft 輸掉的場次） | [`benchmarks/`](benchmarks/) |
| **四關管線規格與各語言複雜度上限** | [`docs/pipeline-spec.md`](docs/pipeline-spec.md) |
| **模型槽位設定**（雲端 API、訂閱 CLI `claude -p`、本機 LoRA、`[models.gate]`） | [`docs/models.zh-TW.md`](docs/models.zh-TW.md) |
| **`zunft/` 完整原始碼地圖** | [`docs/harness-map.md`](docs/harness-map.md) |
| **商業授權**（USD $299 單次全公司買斷） | [`COMMERCIAL-LICENSE.md`](COMMERCIAL-LICENSE.md) |

<!-- TODO: 放一段 20–30 秒的 GIF，展示 `zunft board` 帶一個單元從 KP1 走到 KP4 -->

---

## ⚠️ 先讀這段：Zunft 不是自動駕駛

大多數 harness 都想把人拿掉。**Zunft 刻意反過來。**它要解決的問題不是「AI 寫錯程式」，而是**膨脹（expansion）**：在一輪又一輪的原型之間，AI 代理一點一點誤解你的意圖，一心追求「完美」，一層疊一層，最後誰也駕馭不了。最難的不是修正偏離，而是*發現*偏離。

Zunft 沒辦法替你發現。它做的是讓偏離**浮出檯面**，讓迴路裡的人抓得到：

| 角色 | 做什麼 |
|---|---|
| **你（人類）** | 決定產品是什麼、質疑結構圖，並在 Maintainer 開始走偏時**按下暫停**。 |
| **Maintainer（你的 AI 代理）** | 研究參考產品、起草 `structure_map.md` 和 spec、操作 `zunft` CLI。絕不親手寫產品程式碼。 |
| **產線（Architect → Auditor → Builder）** | 一個單元接一個單元執行講定的結構圖，有任何不對勁就大聲失敗。 |

### 正確用法

1. **在任何程式碼出現之前，先和 Maintainer 針對結構圖來回討論。**問它為什麼不同的參考產品結構差這麼多、哪些部分真的符合你的需求、每個單元該做什麼、不該做什麼。這段對話的品質，決定了產品的上限。
2. **盯著看，隨時打斷。**如果 Maintainer 一開始就誤解你，當下就停，不要等產線跑完。這是 Zunft 最依賴的一項能力。
3. **就算沒按暫停，也要讀 Zunft 給的訊號：**
   - 同一個關鍵點**連續失敗兩次**；
   - Architect **連續兩次修改同一份設計**（`check-design` 或 KP2b 審核的 `FLAG` 一直把它退回）；
   - Builder 為了同一個函式送了很多次（`zunft py <單元>` 會幫你數）；
   - 建置後出現複雜度落差警告，或看板把失敗歸因到 `MAINTAINER` 或 `ARCHITECT`；
   - 每個單元的 `audit_report.md` 和最終報告。

   這些訊號通常代表**結構圖或 spec 錯了**，而不是程式碼錯了。
4. **往上游修，然後重建。**修正 `structure_map.md` / `spec.md`，刪掉生成的程式碼，重新建一次。不要手動去補產出的程式碼。

### 適合誰

**Zunft 不是給所有人的工具。**它假設迴圈裡的人有兩樣東西：

- **能從根本拆解結構的批判性思考：**把問題切開，從底層問它到底是什麼，而不是處理表面症狀。（在 [`precheck_all` 重建](docs/case-studies/two-maintainers.md)裡，問題不是「這個函式太長」，而是「語言知識不該放在這裡」。）
- **程式感：**知道程式裡什麼會長大、哪裡是邊界、什麼不該混在一起。不一定要自己會寫。

兩樣都有的人，Zunft 會把他們的判斷變成每一個 AI 步驟、每一次都必須通過的關卡。缺了其中一樣，它會把錯誤的結構圖建得很整齊：測試全綠，但切錯了地方。

Zunft 不提供判斷力，它的關卡也只檢查量得到的東西：綠燈代表通過了這些關卡，不代表沒有錯。

> **關於作者：**我是 2026 年 9 月才開始學程式的。我帶進來的是拆解問題的能力和對程式結構的感覺；程式碼交給模型和關卡，我負責在 AI 走偏時喊停，而不是逐行讀完所有生成的程式碼。這是一個人的經驗，不代表誰都能做到。

一句話：**結構圖弱，做出來的是測試完整但很弱的產品；結構圖強，再加上一個在對的時間點喊停的人，做出來的才是強大又好維護的產品。**

### Zunft 該放在哪裡（80/20 協作定位）

Zunft 的定位是**墊在你現有 AI 工具與專案底下的護欄＋核心鍛造台**，不是要取代整套開發流程：

- **保留你原本的 80% 快速通道**（原型實驗、UI、薄 I/O 外殼、既有舊系統）——用 **`zunft scope`** 在既有大系統上鎖單次任務白名單／禁碰清單（越界或拆鎖留 `FLAG` 紀錄、越界 commit 直接 `BLOCK`＋彈桌面通知），防止 AI 順手改壞鄰居檔案。
- **把 20% 關鍵純核心送進 KP1–KP4**（計費、解析、狀態機、權限與守門規則），讓這 20% 永遠維持低複雜度、可單獨替換。
- **需要跨檔案 PR 總審查時**，用 **`zunft gate diff`**（可接 `[models.gate]`，例如唯讀 `command` 模式的 Claude），對整份 `git diff` 對照 `structure_map.md` 與 `scope` 邊界做系統級審查。

---

## Benchmark（只測到 Zunft 的一半）

> **重要：**以下每一份 benchmark 都是**完全沒有人類參與**跑出來的：丟一個需求進去，建一次就結束。這只測到產線本身，也就是 Zunft 的一半。上面說的來回討論和人類喊停，才是 Zunft 真正為之而生的部分，目前還沒被測量，也是最難公平測量的部分。

同一份 app 等級的需求（[`local-vault`](benchmarks/local-vault-phase1/)：用 Rust + TypeScript 寫的 Markdown 筆記引擎），用同一套與語言無關的測試資料評分（B／D 顯示有記錄用量的第 2 輪；第 1 輪同樣收錄在 [`benchmarks/local-vault-phase1/`](benchmarks/local-vault-phase1/)）：

| | A — Zunft | A1 — Zunft，本機 LoRA 重建 | C — Opus + 結構圖 | B — 單純 Opus | D — 單純 Haiku |
|---|---|---|---|---|---|
| 硬性檢查通過數 | 152 / 154 | **154 / 154** | **154 / 154** | 153 / 154 | **154 / 154** |
| Policy 項目 | 48 / 51 | 48 / 51 | **51 / 51** | 51 / 51 | 49 / 51 |
| 程式碼行數（nloc） | **396** | 455 | 1,290 | 1,581 *（第 1 輪：2,416）* | 1,509 *（第 1 輪：1,510）* |
| 最高循環複雜度 | **9** | 10 | 24 | 22 *（第 1 輪：28）* | 21 *（第 1 輪：15）* |
| 複雜度超過 10 的函式數 | **0** | **0** | 7 | 8 *（第 1 輪：16）* | 12 *（第 1 輪：8）* |
| 複雜度超過 15 的函式數 | **0** | **0** | 2 | 3 *（第 1 輪：8）* | 4 *（第 1 輪：0）* |
| 產線（Architect + Auditor + Builder） | 31 次呼叫，約 11 萬 token，$0.08 | 46 次呼叫，$0.20（Auditor 和大部分 Builder 在本機 GPU 上跑，$0） | — | — | — |
| Maintainer / 代理對話 | 約 36 萬新 token，29 分鐘 | 約 28.9 萬新 token，47 分鐘 | **8.8 萬 token，5.2 分鐘** | 10.8 萬 token，8.0 分鐘 | 14.0 萬 token，6.0 分鐘 |

*A1*（[`examples/local-vault-hybrid/`](examples/local-vault-hybrid/)）是之後的一次 Zunft 重建：Auditor 和 Builder 用作者自己訓練的 [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)（不是原版 Gemma），Architect 和最難的 3 個 Rust 函式用 DeepSeek。它的結構圖是在 A 組的 `<h7>` 錯誤之後修正過的（補上「只有 `h1`–`h6`」），所以這是「用更好的結構圖重建」，不是同一個起點的比較。

**這代表什麼：**
- **結構圖本身的價值可以遷移：**只把 A 組的 `structure_map.md` 交給單純的 Opus 代理（C 組），它用的 token 比其他單純代理組都少（8.8 萬 vs. 10.8 萬–14.0 萬）、寫得更精簡（1,290 行），而且拿到全滿分（硬性 154/154、policy 51/51）。
- **產線關卡負責鎖住複雜度天花板：**A 組行數約只有 C 組的三分之一（含 Rust CLI 共 396 行），而且和 A1 是**僅有的兩組沒有任何函式超過 CCN 10**（C 組照著結構圖寫，但沒有機械上限，它的 `render_markdown` 依然長到 CCN 24）。
- **誠實的取捨：**壓低複雜度沒有讓正確性崩掉，但 A 組漏掉的兩處來自單元 spec 邊界沒寫死（`<h7>` 沒在單元規格裡限制上限），且 Maintainer 對話仍是主要 token 開銷。用修正後的結構圖重建（A1）就補上了這兩處，程式依然小而扁平。四份 benchmark（包括較早 Zunft 輸掉的場次）都完整放在 **[`benchmarks/`](benchmarks/)**。

---

## 運作方式

```mermaid
flowchart LR
  M["你 + 你的代理<br/>structure_map.md · spec.md"] --> KP1{{"KP1<br/>準備檢查"}}
  KP1 --> A["Architect<br/>設計 + 測試案例"] --> KP2{{"KP2<br/>設計檢查 +<br/>冷審核"}}
  KP2 --> B["Builder<br/>一次寫一個函式，<br/>看不到測試"] --> KP3{{"KP3<br/>在沙箱中<br/>跑測試"}}
  KP3 --> KP4{{"KP4<br/>組裝 +<br/>Git 防護"}} --> P["✅ 驗證完成的單元"]
  KP1 -.->|失敗| M
  KP2 -.->|失敗| M
  KP3 -.->|失敗：往上游修| A
```

主要靠四條規則：

1. **結構圖才是原始碼，單元程式碼可以丟掉。**你要維護的是 `structure_map.md` 和 spec；生成的單元程式碼只是建置產物，隨時可以刪掉重建。*適用範圍：*這只在建置單元的階段成立。Zunft 是照著結構圖建出單元，不是用來營運一個上線中的系統。產品有了真實使用者之後，資料遷移、相容性承諾和線上 bug 都不是一張結構圖能決定的，有些修改得由人手動進行並審查。
2. **角色分權。**每個角色（Architect、Auditor、Builder）都是獨立的模型呼叫，只拿到很窄的上下文。Auditor 沒有任何對話紀錄；Builder 永遠看不到評分用的測試案例。
3. **失敗即停的關卡。**任何一個關鍵點（KP）沒過，產線就停下，並把問題退回給造成問題的角色，下游不會自己打補丁繞過去。
4. **Git 防護與單次任務邊界鎖。**`product_guard` 會擋下對嚴格路徑的未驗證修改；`zunft scope` 則為既有大系統提供 worktree 隔離的單次任務白名單／禁碰清單（越界或拆鎖留 `FLAG` 稽核紀錄，越界 commit 直接 `BLOCK` 並彈出桌面通知）。

你的代理扮演 **Maintainer**：負責操作 `zunft` CLI，但從不親手寫產品程式碼。完整產線規格見 [`docs/pipeline-spec.md`](docs/pipeline-spec.md)。

### Zunft 和 Spec Kit、Kiro、Tessl 有什麼不同

[GitHub Spec Kit](https://github.github.com/spec-kit/)、[Kiro](https://kiro.dev/) 和 [Tessl](https://tessl.io/) 也都是先寫 spec 再寫程式，也都把程式碼視為從 spec 衍生的產物。Zunft 的出發點和它們一樣，多出來的是「分權」與「強制執行」：

- **關卡是程式，不是 prompt。**每個關鍵點都是確定性的檢查，沒過就停；代理沒辦法用說的繞過去。
- **Builder 是盲的。**它一次只寫一個函式，永遠看不到評分用的測試案例。
- **Auditor 是冷的。**由另一個沒有任何對話紀錄的模型呼叫，在寫任何程式碼之前先檢查文件有沒有矛盾。
- **下游不准補洞。**失敗會被退回給造成問題的角色，而不是在原地修掉。

評價 Zunft 時請看這幾點。如果你已經在用上面其中一個工具，Zunft 是更嚴格、更慢的選項。

---

## 快速上手（全雲端，不需 GPU）

需要 Python ≥ 3.11。沙箱建置（KP3/KP4）需要 Linux 或 WSL2，並安裝 `bwrap`；其餘功能在 macOS 和 Windows 上也能執行。

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft && cd zunft
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mkdir -p ~/.config/zunft ~/.local/share/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml
export DEEPSEEK_API_KEY="sk-your-key"   # 或任何 OpenAI 相容端點

zunft doctor                            # 檢查環境
zunft lang zh-TW                        # 切換為繁體中文
```

<details>
<summary>從套件重構（#15）之前的版本升級</summary>

1. 重新安裝，讓新的 `zunft` 進入點生效：`pip install -e ".[dev]"`。
2. 每個產品各跑一次 `zunft init-product <repo>`：它會把產品的 Git hook 改指向新的 guard（`zunft doctor` 會標出仍指向不存在檔案的 hook）。
3. 如果有 MCP 用戶端是用路徑執行 Zunft 的 server（`tools/cli/server.py`），請改成 `<你的 venv>/bin/python -m zunft.cli.server`。

</details>

建立第一個單元：

```bash
zunft init-product ./my-app             # structure_map.md、acceptance.json、AGENTS.md、Git 防護
zunft init-unit    ./my-app/units/core_unit

zunft check-prep   ./my-app/units/core_unit   # KP1
zunft architect    ./my-app/units/core_unit
zunft check-design ./my-app/units/core_unit   # KP2a
zunft audit        ./my-app/units/core_unit   # KP2b
zunft build-unit   ./my-app/units/core_unit   # KP3
zunft build        ./my-app/units/core_unit   # KP4

zunft cost ./my-app                     # 從 usage.jsonl 統計 token 與美元成本
```

實際使用時，你把 [`structure-map`](skills/structure-map/SKILL.zh-TW.md) skill 交給你的代理，讓它去跑這些指令。你的工作是上面那部分：和它爭論結構圖、留意訊號、在它走偏時喊停。可以開著 `zunft board` 隨時看每個單元的狀態。

---

## 範例

每個範例 `core/` 裡的所有函式都由盲建的 Builder 寫成，零手動修改；每個範例都附上結構圖、spec、測試案例和審核報告。

| 範例 | 語言 | 參考對象 |
|---|---|---|
| [`mini-just`](examples/mini-just/) — 任務執行規劃器 | Rust + Python + TS | casey/just |
| [`local-vault`](examples/local-vault/) — Markdown 筆記引擎 | Rust + TS | Obsidian 式筆記庫 |
| [`focus-log`](examples/focus-log/) — 專注計時與工作日誌（本機模型） | Python | Timewarrior |
| [`bill-split`](examples/bill-split/) — 分帳工具 | TS | Splitwise / Spliit |
| [`env-lint`](examples/env-lint/) — `.env` 檢查工具 | Go | dotenv-linter |
| [`semver-check`](examples/semver-check/) — caret 範圍比對 | Rust | dtolnay/semver |

`sub-ledger`、`log-pulse` 和 `mini-tokei` 是 benchmark 的受測對象，見 [`benchmarks/`](benchmarks/)。支援的單元語言：Python、TypeScript、Go、Rust、C。

---

## 模型與成本

每個產線角色都是 `zunft.toml` 裡的一個 slot，每個 slot 都可以使用：

- **OpenAI 相容 API**（DeepSeek、OpenRouter、OpenAI 等），
- **訂閱制 CLI**（`mode = "command"`，例如 `claude -p`），在空的暫存目錄中執行，或
- **本機 `llama-server`**，例如配套的 [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)（Apache 2.0）。

> **本機模型的結果取決於 CPT-LoRA 訓練。** 這個 repo 裡所有本機模型的執行（例如 [`local-vault-hybrid`](examples/local-vault-hybrid/) 和 [`focus-log`](examples/focus-log/)）用的都是這組持續預訓練 adapters，不是原版 Gemma 4。在作者的實測中，未訓練的原版模型在 Zunft 各角色裡表現不同：會陷入思考迴圈，也無法穩定遵守角色的輸出格式。如果你接上未訓練的本機模型，結果會不一樣。

產線成本（Architect + Auditor + Builder）通常是**每個單元幾美分**；`zunft cost` 會從已提交的 `usage.jsonl` 算出精確數字。**真正的大部分成本是你的 Maintainer 代理對話**，這部分不是由 Zunft 執行或計費（在 `local-vault` benchmark 中，它用掉的 token 約是產線的 3 倍）。模型推薦、作者自己的配置與訓練筆記，見 [`docs/models.zh-TW.md`](docs/models.zh-TW.md) 和 [`docs/lora-data-concept.zh-TW.md`](docs/lora-data-concept.zh-TW.md)。

---

## 其他工具

- **`zunft rules`**：依路徑宣告嚴格程度（`strict`、`guarded`、`shell`、`sandbox`），Zunft 不會強加任何架構。範本：[`templates/structure-map/`](templates/structure-map/)。
- **`zunft board`**：零依賴的網頁看板，顯示產品、單元與產線狀態。加 `--lan` 可以用手機連線（預設啟用 token 驗證）。看板的核心本身就是用 Zunft 建出來的。
- **`zunft lang en | zh-TW`**：切換 CLI 和看板語言。

---

## 現況與已知缺口

Zunft 目前是 **v0.1**。老實說明現況：

- 目前的 benchmark 沒有人類參與，而且只測一次性建置（A 組 1 輪、B／D 組各 2 輪、C 組 1 輪）。Zunft 還不會在 Maintainer 走偏時自動停下，目前要靠你來喊停。最主要的主張，也就是「從結構圖重建能讓產品在多次修改後依然好維護」，需要 phase-2（修改需求）的 benchmark 來驗證，目前還沒做。
- **Harness 本身也需要和它把關的程式碼一樣的紀律。**套件重構已完成（[#15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)）：harness 現在是標準的 `zunft` Python 套件，程式識別字為英文，並有一般的 `zunft` 進入點（`結構圖.md`、JSON 欄位等資料格式不變）。`precheck_all` 已經用 Zunft 自己的產線重建（59 → 4，見[案例](docs/case-studies/two-maintainers.md)），但 harness 整體**還沒有**通過自己的複雜度關卡：仍有 40 個函式超過複雜度 10（ruff C901），也還沒有機制擋住新的超標函式（[#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30)）。

歡迎開 issue，也歡迎重現 benchmark。

## 測試

```bash
pytest -q tests/
```

## 授權條款

**可以直接 `pip install` 嗎？**可以，只要你是個人、非商業組織，或少於 100 人且年營收低於 100 萬美元的企業。較大的公司需要先取得商業授權。

- **Zunft**：個人、小型企業（少於 100 人且年營收低於 100 萬美元）及非商業用途免費，包括用來做商業產品，採用 [PolyForm Small Business 1.0.0](LICENSE)。較大的公司採 **USD $299 單次全公司買斷授權**（涵蓋所有 `v0.x` 與 `v1.x` 版本），詳見 [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md)。
- **你的程式碼屬於你。**授權只涵蓋 Zunft 本身，不涵蓋你用它做出來的東西。
- **LoRA adapters（v1）**：Apache 2.0。

*Zunft* 是德文的「工藝行會」，源自古高地德語 *zumft*：秩序、紀律、合乎規範的標準。
