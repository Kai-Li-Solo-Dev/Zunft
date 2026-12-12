# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> [English](README.md) | **繁體中文**

**Zunft 是為了「人機協作」而生的 harness，不是為了自動化。它防止 AI 開發代理不知不覺偏離你的本意，並讓偏離及早浮現，讓你來得及喊停。**

你和你的 AI 代理（*Maintainer*）先講定產品「是什麼」：一份 `structure_map.md` 和幾份簡短的 spec。接著 Zunft 讓每個單元依序通過四道失敗即停（Fail-Closed）的關卡：設計、冷審核、盲建、驗證組裝。如果發現結構錯了，就修改結構圖，把生成的程式碼丟掉，重新建一次。

**先知道這四件事：**

- **授權：** 個人與小公司（少於 100 人且營收低於 100 萬美元）免費，可以用來做商業產品；更大的公司可以先免費評估 60 天，之後 299 美元一次買斷。不是開源。[詳情](#授權條款)
- **它站在現有工具下面。** 現有程式用 `zunft scope` 鎖住，KP1–KP4 只跑承重的核心，不取代你整個流程。
- **形狀不是免費的。** 建一次比直接叫模型貴（無人那輪 Maintainer 約 36 萬 token、29 分鐘；產線本身 $0.08）。我們賭的是長期：只要一直用 Zunft 維護或整個重建，程式每天都維持在人管得動的大小，不會像全自動駕駛那樣越疊越大、越來越難改。這一點還沒量過。
- **Harness 自己還沒過關。** `zunft/` 裡仍有函式超過 CC 10；目前只有 `precheck_all` 重建過，拆成每個函式 CC ≤ 6。現在 CI 有棘輪擋住其餘函式變得更複雜。

Claude Code、Cursor、Codex、Antigravity、OpenCode，或任何能執行 CLI 的代理都能用。可以全雲端執行（不需要 GPU），也可以搭配為它微調過的小型本機模型：作者自己訓練的 [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)，不是原版 Gemma。

![一個單元從 KP1 走到 KP4，含一次真實關卡阻擋（實機錄製，僅縮短模型等待時間）](docs/demo/zunft-demo.gif)

---

## ⚠️ 先讀這段：Zunft 不是自動駕駛

大多數 harness 都想把人拿掉。**Zunft 刻意反過來。**它要解決的問題不是「AI 寫錯程式」，而是**膨脹（expansion）**：在一輪又一輪的原型之間，AI 代理一點一點誤解你的意圖，一心追求「完美」，一層疊一層，最後誰也駕馭不了。最難的不是修正偏離，而是*發現*偏離。

Zunft 沒辦法替你發現。它做的是讓偏離**浮出檯面**，讓迴路裡的人抓得到：

| 角色 | 做什麼 |
|---|---|
| **你（人類）** | 決定產品是什麼、質疑結構圖，並在 Maintainer 開始走偏時**按下暫停**。 |
| **Maintainer（你的 AI 代理）** | 研究參考產品、起草 `structure_map.md` 和 spec、操作 `zunft` CLI。絕不親手寫產品程式碼。 |
| **產線（Architect → Auditor → Builder）** | 一個單元接一個單元執行講定的結構圖，有任何不對勁就大聲失敗。 |

日常怎麼和它合作（和 Maintainer 來回討論結構圖、要留意的訊號、往上游修、在既有專案裡怎麼放）：[`docs/using-zunft.zh-TW.md`](docs/using-zunft.zh-TW.md)。

### 適合誰

**Zunft 不是給所有人的工具。**它假設迴圈裡的人有兩樣東西：

- **能從根本拆解結構的批判性思考：**把問題切開，從底層問它到底是什麼，而不是處理表面症狀。（在 [`precheck_all` 重建](docs/case-studies/two-maintainers.md)裡，問題不是「這個函式太長」，而是「語言知識不該放在這裡」。）
- **程式感：**知道程式裡什麼會長大、哪裡是邊界、什麼不該混在一起。不一定要自己會寫。

兩樣都有的人，Zunft 會把他們的判斷變成每一個 AI 步驟、每一次都必須通過的關卡。缺了其中一樣，它會把錯誤的結構圖建得很整齊：測試全綠，但切錯了地方。

Zunft 不提供判斷力，它的關卡也只檢查量得到的東西：綠燈代表通過了這些關卡，不代表沒有錯。

**是給你做成自己的版本，不是給每個人一樣的東西。**在 Zunft 裡，確認的是人；AI 是幫忙的工具，不是取代人。判斷既然來自你，你的 Zunft 就該合你的做事方式和你擅長的地方：你的規則、你的結構圖、你選的模型、你留下哪些關卡、關卡要多嚴。照[授權條款](#授權條款)的範圍 fork 它，改成適合你的樣子。

> **關於作者：**我是 2026 年 9 月才開始學程式的。我帶進來的是拆解問題的能力和對程式結構的感覺；程式碼交給模型和關卡，我負責在 AI 走偏時喊停，而不是逐行讀完所有生成的程式碼。這是一個人的經驗，不代表誰都能做到。

一句話：**結構圖弱，做出來的是測試完整但很弱的產品；結構圖強，再加上一個在對的時間點喊停的人，做出來的才是強大又好維護的產品。**

---

## 運作方式

<p align="center"><img src="docs/images/pipeline.zh-TW.png" width="400" alt="Zunft 產線：你和你的代理寫 structure_map.md 和 spec.md；KP1 準備檢查；Architect 寫設計和測試案例；KP2 設計檢查與冷審核；Builder 一次寫一個函式，看不到測試；KP3 在沙箱中跑測試；KP4 組裝並經過 Git 防護；產出驗證完成的單元。選用的 Overall Auditor 在 KP1 之前執行 zunft gate map，開 PR 之前執行 zunft gate diff；只有重大問題（BLOCK 或 FAIL）才退回給你。KP1、KP2 失敗回到你；KP3 失敗回到 Architect。"></p>

<!-- Source: docs/images/pipeline.zh-TW.mmd. Regenerate: npx @mermaid-js/mermaid-cli -i docs/images/pipeline.zh-TW.mmd -o docs/images/pipeline.zh-TW.png -s 2 -b white -->

主要靠四條規則：

1. **結構圖才是原始碼，單元程式碼可以丟掉。**你要維護的是 `structure_map.md` 和 spec；生成的單元程式碼只是建置產物，隨時可以刪掉重建。*適用範圍：*這只在建置單元的階段成立。Zunft 是照著結構圖建出單元，不是用來營運一個上線中的系統。產品有了真實使用者之後，資料遷移、相容性承諾和線上 bug 都不是一張結構圖能決定的，有些修改得由人手動進行並審查。
2. **角色分權。**每個角色（Architect、Auditor、Builder）都是獨立的模型呼叫，只拿到很窄的上下文。Auditor 沒有任何對話紀錄；Builder 永遠看不到評分用的測試案例。
3. **失敗即停的關卡。**任何一個關鍵點（KP）沒過，產線就停下，並把問題退回給造成問題的角色，下游不會自己打補丁繞過去。
4. **Git 防護與單次任務邊界鎖。**`product_guard` 會擋下對嚴格路徑的未驗證修改；`zunft scope` 則為既有大系統提供 worktree 隔離的單次任務白名單／禁碰清單（越界或拆鎖留 `FLAG` 稽核紀錄，越界 commit 直接 `BLOCK` 並彈出桌面通知）。

你的代理扮演 **Maintainer**：負責操作 `zunft` CLI，但從不親手寫產品程式碼。你也可以加一個無狀態的 **Overall Auditor**（`[models.gate]`，例如唯讀的 Claude），在兩個時間點幫你看整體合不合與有沒有重大問題：KP1 之前用 `zunft gate map` 審 `structure_map.md`（`PASS / BLOCK`，次要提醒不擋），開 PR 之前用 `zunft gate diff` 審跨檔案變更（`PASS / FAIL / UNSURE`）。它不會改寫任何東西；設定方式見 [`docs/models.zh-TW.md`](docs/models.zh-TW.md)。完整產線規格見 [`docs/pipeline-spec.zh-TW.md`](docs/pipeline-spec.zh-TW.md)。

和 Spec Kit、Kiro、Tessl 有什麼不同：[`docs/comparison.zh-TW.md`](docs/comparison.zh-TW.md)。

---

## 目前的證據

**結構由人來切，Zunft 負責守住。**Zunft 重建它自己最複雜的函式（`precheck_all`，複雜度 59）時，AI Maintainer 的第一步是把它拆開，並把舊行為鎖成完成標準。人把它停下來，一直追問這個函式到底是做什麼的，直到答案從「這個函式太長」變成「語言知識不該放在 harness 裡」。沒有任何關卡問過這個問題。切法決定之後，關卡負責守住：冷審核在 spec 裡找到三個問題（其中一個是舊行為原本會被鎖進去的舊 bug），簡化關卡擋下測試已經通過、但太複雜的版本，最後核心全部在複雜度 6 以內（`precheck_all` 本身：59 → 4）。完整紀錄：[`docs/case-studies/two-maintainers.md`](docs/case-studies/two-maintainers.md)。

**只有產線、沒有人類參與時**，它能讓程式碼保持精簡：在一個 app 等級的 benchmark 上，硬性檢查通過 152–154／154（單純代理：153–154），程式碼大約只有它們的四分之一到三分之一，而且沒有任何函式的複雜度超過 10，但代價比較高（Maintainer 用了約 36 萬 token、29 分鐘；單純代理是 10.8–14 萬 token、6–8 分鐘）。這測到的是關卡，不是 Zunft 真正為之而生的部分。完整表格（包括 Zunft 輸掉的場次）：[`benchmarks/`](benchmarks/README.zh-TW.md)。

**還沒有證明的：**它能幫到照自己方式做事的其他人（Zunft 是給人 fork 成自己的版本，不是讓每個人得到一樣的結果）、比手動做更快，或從結構圖重建能讓產品在多次修改後依然好維護。

---

## 用 Zunft 做的產品

全程透過 Zunft 產線建置出來的獨立產品：

| 產品 | 簡介 | 規模 / 測試 / 成本 | 連結 |
|---|---|---|---|
| **Zunftlink** | 零 LLM、決定性的規格 ↔ 程式碼漂移檢查工具（Apache-2.0） | 10 單元 · 129 函式 · 1,737 測試 · HTTP API $0.20 | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **Zunenv** | 零 LLM、決定性、分界感知的環境變數與部署設定檢查工具（Apache-2.0） | 9 單元 · 166 函式 · 1,549 測試 · DeepSeek ZDR $3.04 | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunenv) |

---

## 快速上手


需要 Python ≥ 3.11。沙箱建置（KP3/KP4）需要 Linux 或 WSL2，並安裝 `bwrap`；其餘功能在 macOS 和 Windows 上也能執行。

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft && cd zunft
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mkdir -p ~/.config/zunft ~/.local/share/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml
zunft lang zh-TW                        # 切換為繁體中文

zunft models                            # 看每個角色用哪個模型，以及可用預設
zunft models use claude-cli             # 選一個；CLI 預設不需要 API Key
zunft doctor                            # 檢查環境
```

其他預設：`codex-cli`、`gemini-cli`、`deepseek`、`openai --model <模型名>`、`openrouter --model <模型名>`、
`ollama --model <模型名>`、`custom --url <網址> --model <模型名>`。選 API 預設時會告訴你要 export 哪個 key
（例如 `DEEPSEEK_API_KEY`）。加 `--slot builder` 只換一個角色；也可以一行讓每個角色用不同家：
`zunft models use architect=deepseek builder=ollama:<模型名> auditor=gemini-cli gate=claude-cli`。

第一個單元、升級說明與測試：[`docs/quickstart.zh-TW.md`](docs/quickstart.zh-TW.md)。模型與成本：[`docs/models.zh-TW.md`](docs/models.zh-TW.md)。範例：[`examples/`](examples/README.zh-TW.md)。

---

## 延伸閱讀

| 想看什麼 | 直接點這裡 |
|---|---|
| **為什麼做 Zunft**（真實起源故事與誠實複雜度盤點） | [`docs/origin-story.zh-TW.md`](docs/origin-story.zh-TW.md) |
| **人機協作實戰案例與操作手冊**（Claude Code vs. Antigravity 並排對照、真實喊停與成本） | [`docs/case-studies/two-maintainers.md`](docs/case-studies/two-maintainers.md) · [`dogfood-precheck`](examples/dogfood-precheck/CASE_STUDY.md) · [`scope_core`](units/scope_core/CASE_STUDY.md) · [全雲端重建 `bill-split`](docs/case-studies/cloud-run-bill-split.zh-TW.md) |
| **公開基準測試**（完整收錄 Zunft 輸掉的場次） | [`benchmarks/`](benchmarks/) |
| **四關管線規格與各語言複雜度上限** | [`docs/pipeline-spec.zh-TW.md`](docs/pipeline-spec.zh-TW.md) |
| **模型槽位設定**（雲端 API、訂閱 CLI `claude -p`、本機 LoRA、`[models.gate]`） | [`docs/models.zh-TW.md`](docs/models.zh-TW.md) |
| **`zunft/` 完整原始碼地圖** | [`docs/harness-map.zh-TW.md`](docs/harness-map.zh-TW.md) |
| **商業授權**（USD $299 單次全公司買斷） | [`COMMERCIAL-LICENSE.md`](COMMERCIAL-LICENSE.md) |
| **日常使用 Zunft**（訊號、往上游修、80/20 定位、其他工具） | [`docs/using-zunft.zh-TW.md`](docs/using-zunft.zh-TW.md) |
| **完整的快速上手**（第一個單元、升級、測試） | [`docs/quickstart.zh-TW.md`](docs/quickstart.zh-TW.md) |
| **用 Zunft 做出來的完整公開產品**（10 單元、129 函式、1,737 測試、Apache-2.0） | [`Zunftlink`](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **範例** | [`examples/`](examples/README.zh-TW.md) |
| **和 Spec Kit、Kiro、Tessl 的比較** | [`docs/comparison.zh-TW.md`](docs/comparison.zh-TW.md) |

---

## 現況與已知缺口

Zunft 目前是 **v0.1**。老實說明現況：

- 目前的 benchmark 沒有人類參與，而且只測一次性建置（A 組 1 輪、B／D 組各 2 輪、C 組 1 輪）。Zunft 還不會在 Maintainer 走偏時自動停下，目前要靠你來喊停。最主要的主張，也就是「從結構圖重建能讓產品在多次修改後依然好維護」，需要 phase-2（修改需求）的 benchmark 來驗證，目前還沒做。
- **Harness 本身也需要和它把關的程式碼一樣的紀律。**套件重構已完成（[#15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)）：harness 現在是標準的 `zunft` Python 套件，程式識別字為英文，並有一般的 `zunft` 進入點（新產品使用英文檔名，例如 `structure_map.md`；舊產品的中文檔名，例如 `結構圖.md`，仍然可用；資料檔裡的 JSON 欄位不變）。`precheck_all` 已經用 Zunft 自己的產線重建（59 → 4，見[案例](docs/case-studies/two-maintainers.md)），但 harness 整體**還沒有**通過自己的複雜度關卡：仍有 41 個函式超過複雜度 10（ruff C901）。從 [#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30) 起，CI 有一道複雜度棘輪擋住情況變差：新程式必須維持在 CC ≤ 10，清單上的函式只能變簡單（`scripts/complexity_ratchet.py`）。

歡迎開 issue，也歡迎重現 benchmark。

## 授權條款

**可以直接 `pip install` 嗎？**可以，只要你是個人、非商業組織，或少於 100 人且年營收低於 100 萬美元的企業。較大的公司可以先免費評估 60 天，之後需要取得商業授權。

- **Zunft**：個人、小型企業（少於 100 人且年營收低於 100 萬美元）及非商業用途免費，包括用來做商業產品，採用 [PolyForm Small Business 1.0.0](LICENSE)。較大的公司可以先**免費評估 60 天**（見 [LICENSE](LICENSE) 開頭的額外授權），之後採 **USD $299 單次全公司買斷授權**（涵蓋所有 `v0.x` 與 `v1.x` 版本），詳見 [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md)。
- **你的程式碼屬於你。**授權只涵蓋 Zunft 本身，不涵蓋你用它做出來的東西。
- **LoRA adapters（v1）**：Apache 2.0。

*Zunft* 是德文的「工藝行會」，源自古高地德語 *zumft*：秩序、紀律、合乎規範的標準。
