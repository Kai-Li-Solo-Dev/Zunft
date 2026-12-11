# 日常使用 Zunft

> [English](using-zunft.md) | **繁體中文**

## 正確用法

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

## Zunft 該放在哪裡（80/20 協作定位）

Zunft 的定位是**墊在你現有 AI 工具與專案底下的護欄＋核心鍛造台**，不是要取代整套開發流程：

- **保留你原本的 80% 快速通道**（原型實驗、UI、薄 I/O 外殼、既有舊系統）——用 **`zunft scope`** 在既有大系統上鎖單次任務白名單／禁碰清單（越界或拆鎖留 `FLAG` 紀錄、越界 commit 直接 `BLOCK`＋彈桌面通知），防止 AI 順手改壞鄰居檔案。
- **把 20% 關鍵純核心送進 KP1–KP4**（計費、解析、狀態機、權限與守門規則），讓這 20% 永遠維持低複雜度、可單獨替換。
- **在兩個高槓桿節點加上唯讀無狀態的系統級總審查（Overall Auditor）**，透過 `[models.gate]`（例如唯讀 `command` 模式的 Claude——只看整體合不合與重大問題，不給改寫方案）：
  - **`zunft gate map <產品資料夾>`**：進 KP1 前冷審 `structure_map.md`（`PASS / BLOCK`，次要提醒不擋），確認整體符合 Usage 且沒有重大結構問題。
  - **`zunft gate diff <產品資料夾>`**：收尾／開 PR 前冷審跨檔變更（`PASS / FAIL / UNSURE`），對照 `structure_map.md`、`[guard]`（`strict`／`shell`）邊界與 `scope` 規則。

## 其他工具

- **`zunft rules`**：依路徑宣告嚴格程度（`strict`、`guarded`、`shell`、`sandbox`），Zunft 不會強加任何架構。範本：[`templates/structure-map/`](../templates/structure-map/)。
- **`zunft board`**：零依賴的網頁看板，顯示產品、單元與產線狀態。加 `--lan` 可以用手機連線（預設啟用 token 驗證）。看板的核心本身就是用 Zunft 建出來的。
- **`zunft lang en | zh-TW`**：切換 CLI 和看板語言。
