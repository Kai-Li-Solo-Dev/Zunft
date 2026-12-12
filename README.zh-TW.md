# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> [English](README.md) | **繁體中文**

**Zunft 是為了「人機協作」而生的 harness，不是為了自動化。它防止 AI 開發代理不知不覺偏離你的本意，並讓偏離及早浮現，讓你來得及喊停。**

**你維護結構圖，AI 重建程式碼。**你和你的 AI 代理先講定一份 `structure_map.md` 和幾份簡短的 spec，Zunft 讓每個單元通過四道失敗即停的關卡。結構錯了，就改結構圖、丟掉程式碼、重建。

Claude Code、Cursor、Codex、Antigravity、OpenCode，或任何能執行 CLI 的代理都能用；可用雲端模型，也可用[本機小型 LoRA 模型](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)。
**授權：**原始碼公開，但不是開源；個人與少於 100 人且營收低於 100 萬美元的公司免費。[詳情](#授權條款)

**文件：**[快速上手](docs/quickstart.zh-TW.md) · [日常使用](docs/using-zunft.zh-TW.md) · [產線規格](docs/pipeline-spec.zh-TW.md) · [模型設定](docs/models.zh-TW.md) · [Benchmark](benchmarks/README.zh-TW.md) · [案例](docs/case-studies/two-maintainers.md) · [比較](docs/comparison.zh-TW.md) · [全部文件](#文件)

![一個單元從 KP1 走到 KP4，含一次真實關卡阻擋（實機錄製，僅縮短模型等待時間）](docs/demo/zunft-demo.gif)

---

## 它做出了什麼

| 產品 | 簡介 | 規模 | 連結 |
|---|---|---|---|
| **Zunftlink** | 零 LLM 的規格 ↔ 程式碼漂移檢查工具（Apache-2.0） | 10 單元 · 129 函式 · 1,737 測試 | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **Zunenv** | 零 LLM 的環境變數與部署設定檢查工具（Apache-2.0） | 9 單元 · 166 函式 · 1,549 測試 | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunenv) |

- **人來切，關卡來守。**重建自己最複雜的函式（`precheck_all`，複雜度 59）時，AI Maintainer 先想把它拆開、把舊行為鎖成標準。人把它停下來，追問這個函式到底是做什麼的，答案是「語言知識不該放在 harness 裡」。之後關卡守住了這個切法：冷審核抓到三個 spec 問題（其中一個是舊 bug），最後降到複雜度 4。[完整紀錄](docs/case-studies/two-maintainers.md)
- **只有產線也能讓程式碼精簡。**在沒有人類參與的 app 等級 benchmark 上：檢查通過 152–154／154（單純代理：153–154），程式碼只有它們的四分之一到三分之一，代價是大約 3 倍的 token 和 4 倍的時間。[完整表格，含輸掉的場次](benchmarks/README.zh-TW.md)
- **還沒有證明的：**別人能得到同樣的結果、比手動更快，或重建能讓產品在多次修改後依然好維護。

---

## 運作方式

問題不是「AI 寫錯程式」，而是**膨脹**：代理一點一點誤解意圖，一層疊一層，最後誰也駕馭不了。Zunft 沒辦法替你發現偏離，它做的是讓偏離**浮出檯面**，讓你能喊停。

| 角色 | 做什麼 |
|---|---|
| **你** | 決定產品是什麼、質疑結構圖、**按下暫停**。 |
| **Maintainer**（你的 AI 代理） | 起草結構圖和 spec、操作 `zunft` CLI。絕不親手寫產品程式碼。 |
| **產線**（Architect → Auditor → Builder） | 一個單元接一個單元照結構圖建置，不對勁就大聲失敗。 |

<p align="center"><img src="docs/images/pipeline.zh-TW.png" width="400" alt="Zunft 產線：你和你的代理寫 structure_map.md 和 spec.md；KP1 準備檢查；Architect 寫設計和測試案例；KP2 設計檢查與冷審核；Builder 一次寫一個函式，看不到測試；KP3 在沙箱中跑測試；KP4 組裝並經過 Git 防護；產出驗證完成的單元。選用的 Overall Auditor 在 KP1 之前執行 zunft gate map，開 PR 之前執行 zunft gate diff；只有重大問題（BLOCK 或 FAIL）才退回給你。KP1、KP2 失敗回到你；KP3 失敗回到 Architect。"></p>

<!-- Source: docs/images/pipeline.zh-TW.mmd. Regenerate: npx @mermaid-js/mermaid-cli -i docs/images/pipeline.zh-TW.mmd -o docs/images/pipeline.zh-TW.png -s 2 -b white -->

1. **結構圖才是原始碼，單元程式碼可以丟掉。**建置單元時隨時刪掉重建；產品有了真實使用者之後，有些修改仍得由人手動進行並審查。
2. **角色分權。**每個角色都是獨立的模型呼叫。Auditor 沒有對話紀錄；Builder 看不到評分用的測試。
3. **失敗即停。**任何關卡沒過，產線就停下，退回給造成問題的角色。
4. **Git 防護與任務邊界。**`product_guard` 擋下未驗證的修改；`zunft scope` 鎖住既有程式，讓 Zunft 只跑承重的核心，站在你現有工具的下面。

日常使用、要留意的訊號，以及選用的 Overall Auditor：[`docs/using-zunft.zh-TW.md`](docs/using-zunft.zh-TW.md) · [`docs/models.zh-TW.md`](docs/models.zh-TW.md)。

---

## 快速上手

需要 Python ≥ 3.11。沙箱建置（KP3/KP4）需要 Linux 或 WSL2，並安裝 `bwrap`。

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft && cd zunft
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mkdir -p ~/.config/zunft ~/.local/share/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml
zunft lang zh-TW                        # 切換為繁體中文

zunft models use claude-cli             # 或 codex-cli、gemini-cli、deepseek、ollama…
zunft doctor                            # 檢查環境
```

第一個單元：[`docs/quickstart.zh-TW.md`](docs/quickstart.zh-TW.md)。所有預設與分角色設定模型：[`docs/models.zh-TW.md`](docs/models.zh-TW.md)。

---

## Zunft 適合你嗎？

Zunft 不是自動駕駛。它假設迴圈裡的人有：

- **能從根本拆解結構的批判性思考**：問問題到底是什麼，而不是處理表面症狀。
- **程式感**：知道什麼會長大、哪裡是邊界、什麼不該混在一起。不一定要自己會寫。

兩樣都有，Zunft 會把你的判斷變成每個 AI 步驟都必須通過的關卡。缺了任何一樣，它會把錯誤的結構圖建得很整齊：測試全綠，但切錯了地方。綠燈代表通過了這些關卡，不代表沒有錯。

**前期成本比較高**，比直接叫模型貴。我們賭的是（還沒量過）：透過 Zunft 建置和重建的程式碼，能一直維持在人管得動的大小。

> **關於作者：**我是 2026 年 9 月才開始學程式的。我帶進來的是拆解問題的能力和對結構的感覺；程式碼交給模型和關卡，我負責在 AI 走偏時喊停。這是一個人的經驗，不代表誰都能做到。

---

## 現況與已知缺口

Zunft 目前是 **v0.1**。

- **Benchmark 還很薄：**一次性建置、沒有人類參與、每組 1 到 2 輪。最主要的主張需要「修改需求」的 benchmark 來驗證，目前還沒做。
- **Zunft 不會自己擋下偏離**，要靠你來喊停。
- **Harness 自己還沒過關：**`zunft/` 裡仍有 41 個函式超過複雜度 10。CI 有一道棘輪（[#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30)）擋住情況變差。

歡迎開 issue，也歡迎重現 benchmark。

---

## 文件

| 入門 | 深入 | 證據 |
|---|---|---|
| [快速上手](docs/quickstart.zh-TW.md) | [產線規格與複雜度上限](docs/pipeline-spec.zh-TW.md) | [Benchmark](benchmarks/README.zh-TW.md) |
| [日常使用](docs/using-zunft.zh-TW.md) | [模型槽位與成本](docs/models.zh-TW.md) | [兩個 Maintainer（precheck_all）](docs/case-studies/two-maintainers.md) |
| [範例](examples/README.zh-TW.md) | [`zunft/` 原始碼地圖](docs/harness-map.zh-TW.md) | [全雲端重建 `bill-split`](docs/case-studies/cloud-run-bill-split.zh-TW.md) |
| [和 Spec Kit、Kiro、Tessl 的比較](docs/comparison.zh-TW.md) | [為什麼做 Zunft](docs/origin-story.zh-TW.md) | [`dogfood-precheck`](examples/dogfood-precheck/CASE_STUDY.md) · [`scope_core`](units/scope_core/CASE_STUDY.md) |

---

## 授權條款

- **Zunft：**個人、非商業用途，以及少於 100 人且年營收低於 100 萬美元的企業免費，包括用來做商業產品，採用 [PolyForm Small Business 1.0.0](LICENSE)。較大的公司可以先免費評估 60 天，之後 **USD $299 單次全公司買斷**（涵蓋所有 `v0.x` 與 `v1.x`），詳見 [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md)。
- **你的程式碼屬於你。**授權只涵蓋 Zunft 本身，不涵蓋你用它做出來的東西。
- **LoRA adapters（v1）**：Apache 2.0。

*Zunft* 是德文的「工藝行會」，源自古高地德語 *zumft*：秩序、紀律、合乎規範的標準。
