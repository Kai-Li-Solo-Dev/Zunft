# 事實包格式（設計草稿）

> 狀態：**草稿**，還沒進 KP1，也還沒有程式碼。內容定案後再補英文版。
> 範圍：掃描器（Zunftlink、Zunenv）→ 事實包 → Overall Auditor。Cold Auditor（KP2b）放在第 8 節「之後」。

## 0. 為什麼要做

現在的 auditor 同時做兩件不同的事：

| | 找問題 | 把工作做完 |
|---|---|---|
| 回答什麼 | 有沒有問題、在哪 | 全部列出、分類、說原因、給下一步 |
| 好答案的樣子 | 可以很短，可以是「沒看到」 | 越完整越好 |
| 模型的壓力 | 低 | 高：交出很少的東西就像沒做好 |

壓力高的時候，模型會**湊**：把不是問題的東西講成問題，或者把收得不齊的事實用推理補起來。這種錯誤看起來跟真的發現一樣，很難分辨。

目前的例子：

- Cold Auditor 的 prompt（`zunft/pipeline/kp_audit_pack.py`）要求「必須先逐條列出每個 REQ」「每個邊界值都要有測資」「空泛 FLAG 視為無效」。
- `gate diff` 的 prompt（`zunft/scout/gate_bench.py`）要求「evaluate EVERY rule」。

本設計把「收集事實」和「判斷」拆開，讓 auditor 只做「找問題」。

## 1. 四層分工

| 層 | 誰 | 做什麼 | 不做什麼 |
|---|---|---|---|
| 1 廣掃 | Zunftlink、Zunenv | 指出**可能**有問題的地方 | 不判斷是不是真的問題 |
| 2 事實包 | 本設計 | 把每個可疑點的原文、位置、沒看到的部分**原樣**收齊 | 不改寫、不重算、不判斷原因 |
| 3 判斷 | Overall Auditor（LLM） | 回答「有問題 / 沒看到問題 / 不確定」，並指到證據 | 不列全部、不分類、不給修法 |
| 4 完成 | 人 + Maintainer | 決定修不修、怎麼修 | — |

第 2 層沿用 `zunft/cli/fact_report.py` 已有的原則：**不改寫、不重算、不挑欄位、不判斷原因；來源不在就寫「沒有紀錄」**。

每一層只做一件事，出錯時可以分清楚是「事實沒收齊」（第 2 層）還是「判斷錯了」（第 3 層）。

## 2. 格式

一個事實包對應**一次**掃描器的執行：

```json
{
  "packet_version": 1,
  "source": {
    "tool": "zunenv",
    "tool_version": "0.1.0",
    "command": "zunenv check . --json",
    "exit_code": 1
  },
  "items": [
    {
      "id": "zunenv::app_runtime::DATABASE_URL",
      "kind": "missing_declaration",
      "evidence": [
        {
          "file": "app/db.py",
          "line_start": 12,
          "line_end": 12,
          "symbol": null,
          "text": "url = os.environ[\"DATABASE_URL\"]"
        }
      ],
      "raw": { "...": "掃描器對這一筆的原始輸出，整份保留" }
    }
  ],
  "not_seen": [
    { "path": "deploy/start.sh", "why": "unsupported", "detail": "rule: .sh not parsed" }
  ],
  "excluded": [
    { "path": "vendor/", "why": "config", "detail": "zunenv.toml exclude_dirs" }
  ],
  "truncated": false
}
```

### 欄位

| 欄位 | 意思 | 規則 |
|---|---|---|
| `id` | `<工具>::<工具自己的 id>` | 工具原本的 id 不改，只加前綴 |
| `kind` | 掃描器給的類別 | **原樣**，不換名字、不合併 |
| `evidence[]` | 每一段原文：檔案、行號、符號、原文 | 原文從檔案直接讀，不摘要。兩邊都有的（spec 和 code）兩邊都要放 |
| `raw` | 掃描器對這一筆的原始輸出 | 整份保留，給人查證用；auditor 不必讀 |
| `not_seen[]` | **想看但看不到**的部分：讀不了、格式不支援、只解析一半、動態查詢 | 沒有就給空陣列，不能省略這個欄位 |
| `excluded[]` | **人決定不看**的部分：設定檔排除的 | 和 `not_seen` 分開 |
| `truncated` | 事實包有沒有因為太大被截斷 | 截斷時寫明截在哪 |

### 三條不能破的規則

1. **不判斷**：事實包裡沒有「嚴重度」「建議」「原因」這類欄位。
2. **不悄悄掉東西**：掃描器回報了，但事實包收不到原文的，那一筆照樣放進 `items`，`evidence` 裡寫 `"text": null` 並在 `not_seen` 加一筆說明為什麼。
3. **`not_seen` 和 `excluded` 要分開**：人刻意排除的是一個決定，不是盲點；讀不到的才是盲點。

## 3. Auditor 怎麼讀、怎麼答

### 答案格式

```json
{
  "answer": "有問題" | "沒看到問題" | "不確定",
  "points": [
    { "id": "zunenv::app_runtime::DATABASE_URL", "quote": "url = os.environ[\"DATABASE_URL\"]", "why": "一句話" }
  ]
}
```

- `沒看到問題` 時 `points` 可以是空的。**短答案也是好答案**，prompt 裡要明講這一點。
- `有問題` 時只要列出它有把握的點，**不必列全部**。
- 沒有把握就答 `不確定`。不能為了選邊而硬選。

### 程式檢查（不用再問一次 AI）

答案回來後，由程式（不是模型）檢查：

| 檢查 | 不通過時 |
|---|---|
| 每個 `point.id` 都存在於事實包 | 這個 point 作廢，記錄「指到不存在的 id」 |
| 每個 `point.quote`（空白正規化後）是該 item 某段 `evidence.text` 的子字串 | 這個 point 作廢，記錄「引用對不上」 |
| `answer` 是 `有問題`，但 point 全部作廢 | 降為 `不確定` |
| `answer` 是 `沒看到問題`，但 `not_seen` 不是空的或 `truncated` 為真 | 降為 `不確定`（`excluded` 不算） |

作廢的 point 照樣寫進報告，標明作廢原因。這是**量測模型會不會編造**最直接的數字。

### 給人看的報告

和 `fact_report.py` 一樣，一段一段貼，每段寫來源：

1. 答案（降級過的話，寫原答案和降級原因）
2. 有效的 points，每個附上它指到的原文
3. 作廢的 points 和原因
4. `not_seen`（看不到的部分）
5. `excluded`（刻意不看的部分）
6. 完整事實包的檔案位置

## 4. 兩個掃描器現在和這個格式差多少

| 項目 | Zunenv | Zunftlink |
|---|---|---|
| 每一筆的原文 | 有：`verdicts[].evidence`（file / line / snippet） | **只有 suspect 有**（`check --json` 的 `suspects`）；`orphans` 沒附原文 |
| 看不到的部分 | 有：`coverage` 的 `unsupported` / `partial_parse` / `unreadable`，加上 `undecided` | **沒有對應欄位** |
| 刻意排除的部分 | 有：`coverage.excluded` | 有設定（`exclude_dirs`），但輸出裡沒有列出來 |
| 會不會悄悄掉東西 | 設計上不會（"No false clean"） | **會**：`store.py` 的 `build_suspect_packets` 找不到 spec part 時直接 `continue`，那一筆不見了 |

Zunftlink 要補的兩件事和這個格式無關，本來就該補：

- orphan 也要附原文（或寫明為什麼沒有）。
- `build_suspect_packets` 跳過的那一筆要留下紀錄，不能直接消失。

## 5. 事實包放在哪裡做

**建議：先放在 Zunft 裡做轉接層**，例如 `zunft/facts/`：

- 讀各掃描器的 `--json` 輸出，轉成事實包。
- 每個掃描器一個小轉接函式，共用的部分（讀原文、空白正規化、子字串檢查）只寫一次。
- 不動兩個掃描器的輸出格式；它們是獨立的 Apache-2.0 產品，別人可能已經在用它們的 JSON。

等格式用穩了，再決定要不要讓掃描器直接輸出事實包。

這個轉接層本身照 Zunft 的流程做：先寫 `structure_map.md`，過 `zunft gate map`，再進 KP1–KP4。

## 6. 怎麼量

用 `zunft/scout/gate_bench.py` 的做法，準備同一批例子，比較「現在的 prompt + 原始輸出」和「新 prompt + 事實包」：

| 量什麼 | 想看到 |
|---|---|
| 假問題：例子裡沒有問題，模型卻說有 | 變少 |
| 漏掉：例子裡有問題，模型說沒有 | **不變多** |
| 作廢的 points 比例 | 有數字可以追蹤；越低越好 |
| 不確定的比例 | 不要高到沒用（看不到的部分真的存在時才該出現） |

例子至少要包含：

- 真的有問題
- 看起來可疑但其實沒問題（例如 Zunenv 有人類決定紀錄的）
- 有 `not_seen` 的
- 被截斷的

**假問題變少、漏掉沒變多**，這個方向才算成立。只有假問題變少、漏掉也變多，等於只是讓模型變懶。

## 7. 不做什麼

- 不在事實包裡加嚴重度、建議或原因。
- 不讓 auditor 給修法或下一步；下一步是第 4 層的事。
- 不取代掃描器本身的判斷。`kind` 是掃描器的話，原樣保留。
- 不為了湊完整而要求 auditor 逐條回答每一筆。

## 8. 之後（不在這份草稿的範圍）

- **Cold Auditor（KP2b）**：它的輸入是 spec / design / cases，不是掃描器輸出，但可以用同一個答案格式和同一套程式檢查。可以把每條 REQ 當成一個 item，`evidence` 放 spec 那一行、design 對應的那一行、cases 裡測到它的題。逐條必答的要求要拿掉還是保留，等第 6 節量完再決定。
- **`gate diff`**：「evaluate EVERY rule」可以改成同一個答案格式。

## 9. 待決定（要人拍板）

1. `not_seen` 不是空的時候，`沒看到問題` 一律降為 `不確定`，會不會太嚴？例如 repo 裡有一個讀不了的二進位檔，跟這次的問題完全無關。要不要只算和 items 同一個目錄或同一個邊界的？
2. 答案用中文三個詞（`有問題` / `沒看到問題` / `不確定`），還是沿用現有的 `FAIL` / `PASS` / `UNSURE`？沿用比較容易接上現有的 `verdict_exit_code`；中文比較不像在「打分數」。
3. Zunftlink 那兩個缺口（orphan 沒原文、`continue` 掉資料），要先在 Zunftlink 修，還是由轉接層先記錄下來？
