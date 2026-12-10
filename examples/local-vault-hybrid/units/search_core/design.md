# search_core Design

## Shared Types (types.ts)
- `SearchableNote`: `{ key: string; title: string; body: string; tags: string[] }`
- `SearchHit`: `{ key: string; title: string; score: number }` — exactly these three fields, no extras.

## Functions

### searchNotes
- 拿到：`notes: SearchableNote[]`, `query: string`
- 交出：`SearchHit[]`
- 要做的事：若 `!Array.isArray(notes)` 则 `throw new Error("notes must be an array")`；若 `typeof query !== "string"` 则 `throw new Error("query must be a string")`；`tokens = query.trim().toLowerCase().split(/\s+/).filter(Boolean)`，若 `tokens.length === 0` 则 `return []`；對每個 `note`，令 `t = note.title.toLowerCase()`、`b = note.body.toLowerCase()`，計算 `scores = tokens.map(tok => Number(t.includes(tok)) * 10 + Number(b.includes(tok)))`，若 `scores.every(s => s > 0)` 則加入 `{ key: note.key, title: note.title, score: scores.reduce((a, c) => a + c, 0) }`；依 `(b.score - a.score) || (Number(a.key > b.key) - Number(a.key < b.key))` 排序回傳。
- 例子：
  - `searchNotes([{ key: "home", title: "Home", body: "See [[Project Alpha|Alpha]] #index", tags: ["index"] }, { key: "project alpha", title: "Project Alpha", body: "Details & **bold**", tags: [] }], "alpha")` → `[{ key: "project alpha", title: "Project Alpha", score: 10 }, { key: "home", title: "Home", score: 1 }]`（title 命中 +10 排在 body 命中 +1 前）。
  - `searchNotes(notes, "  ")` → `[]`（无 token）。
  - `searchNotes(notes, "alpha bold")` → 只有 `project alpha` 同时命中两个 token：title 命中 `alpha` +10，body 命中 `bold` +1 → `[{ key: "project alpha", title: "Project Alpha", score: 11 }]`。
  - `searchNotes("not array", "x")` → 抛出 `Error("notes must be an array")`。
  - `searchNotes([], 123)` → 抛出 `Error("query must be a string")`。
- compare：路數 7、巢狀 2、行數 15（勝出：B）

### filterByTag
- 拿到：`notes: SearchableNote[]`, `tag: string`
- 交出：`SearchableNote[]`
- 要做的事：若 `!Array.isArray(notes)` 则 `throw new Error("notes must be an array")`；若 `typeof tag !== "string"` 则 `throw new Error("tag must be a string")`；`normalized = tag.trim()`，若 `normalized` 以 `"#"` 开头则 `normalized = normalized.slice(1)`，`normalized = normalized.toLowerCase()`，若 `normalized.length === 0` 则 `return []`；`result = notes.filter(note => note.tags.some(t => t.toLowerCase() === normalized))`；对 `result` 排序：`a.key < b.key ? -1 : a.key > b.key ? 1 : 0`；`return result`。
- 例子：
  - `filterByTag([{ key: "home", title: "Home", body: "", tags: ["index"] }, { key: "project alpha", title: "Project Alpha", body: "", tags: ["work"] }], "#Index")` → `[{ key: "home", title: "Home", body: "", tags: ["index"] }]`（trim + 去 `#` + 小写后为 `"index"`）。
  - `filterByTag(notes, "  #  ")` → `[]`（归一化后为空）。
  - `filterByTag(notes, "WORK")` → 返回 `project alpha` 那条（tag 小写比较）。
  - `filterByTag(null, "x")` → 抛出 `Error("notes must be an array")`。
  - `filterByTag([], 42)` → 抛出 `Error("tag must be a string")`。

## Requirement Coverage
- 1: searchNotes
- 2: filterByTag
