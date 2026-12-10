# graph_core — Design

Pure TypeScript vault link graph. All shared interfaces live in `types.ts`
(`WikiLink`, `ParsedNote`, `VaultGraph`, `BrokenLink`, `VaultSummary`).
No file I/O, no external deps.

Sorting convention: plain `Array.prototype.sort()` (UTF-16 lexicographic) for string arrays, and `<` / `>` comparator for `BrokenLink` objects. Never use `localeCompare`.

---

### buildVaultGraph
- 拿到：notes: ParsedNote[]
- 交出：`VaultGraph` — `{ outgoing: Record<string, string[]>; backlinks: Record<string, string[]> }`.
- 要做的事：
  1. 若 `!Array.isArray(notes) || notes.length === 0`，`throw new Error("notes must be a non-empty array")`。
  2. 用 `notes.forEach` 驗證每個元素：`[Boolean(n), typeof n === "object", typeof n?.key === "string", Boolean(n?.key), typeof n?.title === "string", Array.isArray(n?.links), Array.isArray(n?.tags)].every(Boolean)`，否則 `throw new Error("invalid note")`。
  3. 令 `keys = new Set(notes.map(n => n.key))`，用 `Object.fromEntries(notes.map(n => [n.key, new Set<string>()]))` 初始化 `outSets` 與 `backSets`。
  4. 用 `notes.forEach(n => n.links.filter(l => keys.has(l.normalized)).forEach(l => { outSets[n.key].add(l.normalized); backSets[l.normalized].add(n.key); }))` 填充所有有效出邊與反向連結（忽略不存在的 target）。
  5. 用 `Object.fromEntries` 將 `outSets`、`backSets` 各自轉為 `[...s].sort()`（無 comparator）得到 `outgoing` 與 `backlinks`，返回 `{ outgoing, backlinks }`。
- 例子：
  - 輸入 `notes = [{ title: "Home", key: "home", links: [{ target: "Project Alpha", normalized: "project alpha", display: "Alpha" }, { target: "Project Alpha", normalized: "project alpha", display: "Alpha" }, { target: "Ghost", normalized: "ghost", display: "Ghost" }], tags: ["index"] }, { title: "Project Alpha", key: "project alpha", links: [], tags: [] }]`
  - 輸出 `{ outgoing: { "home": ["project alpha"], "project alpha": [] }, backlinks: { "home": [], "project alpha": ["home"] } }`（重複 link 去重；`ghost` 不存在被忽略）。
  - 輸入 `notes = []` -> 拋 `Error("notes must be a non-empty array")`。
  - 輸入 `notes = null` -> 拋 `Error("notes must be a non-empty array")`。
  - 輸入 `notes = [{ title: "X", key: "", links: [], tags: [] }]` -> 拋 `Error("invalid note")`。

---
- compare：路數 4、巢狀 0、行數 14（勝出：B）

### findOrphansAndBroken
- 拿到：notes: ParsedNote[], graph: VaultGraph
- 交出：`{ orphans: string[]; broken: BrokenLink[] }`，其中 `BrokenLink = { source: string; target: string }`。
- 要做的事：
  1. `const keys = new Set(notes.map(n => n.key))`。
  2. `const orphans: string[] = []`；遍歷 `notes`：若 `(graph.outgoing[note.key] ?? []).length === 0` 且 `(graph.backlinks[note.key] ?? []).length === 0`，則 `orphans.push(note.key)`。
  3. `orphans.sort()`（無 comparator）。
  4. `const seen = new Set<string>()`；`const broken: BrokenLink[] = []`；遍歷 `notes`，對每個 `link of note.links`：若 `!keys.has(link.normalized)`，令 `id = note.key + "\u0000" + link.normalized`；若 `!seen.has(id)`，則 `seen.add(id)` 且 `broken.push({ source: note.key, target: link.normalized })`（同一 source+target 只保留一次）。
  5. 排序 `broken`：比較器先比 `source`（用 `<` / `>`），相等再比 `target`（用 `<` / `>`），返回 -1 / 1 / 0。
  6. 返回 `{ orphans, broken }`。
- 例子：
  - 輸入 `notes = [{ title: "Home", key: "home", links: [{ target: "Project Alpha", normalized: "project alpha", display: "Alpha" }], tags: ["index"] }, { title: "Project Alpha", key: "project alpha", links: [], tags: [] }]`，`graph = { outgoing: { "home": ["project alpha"], "project alpha": [] }, backlinks: { "home": [], "project alpha": ["home"] } }` -> 輸出 `{ orphans: [], broken: [] }`。
  - 輸入 `notes = [{ title: "A", key: "a", links: [{ target: "Missing", normalized: "missing", display: "Missing" }], tags: [] }, { title: "B", key: "b", links: [], tags: [] }]`，`graph = { outgoing: { "a": [], "b": [] }, backlinks: { "a": [], "b": [] } }` -> 輸出 `{ orphans: ["a", "b"], broken: [{ source: "a", target: "missing" }] }`。
  - 輸入 `notes = []`，`graph = { outgoing: {}, backlinks: {} }` -> 輸出 `{ orphans: [], broken: [] }`。

---

### summarizeVault
- 拿到：notes: ParsedNote[], graph: VaultGraph
- 交出：`VaultSummary` — `{ note_count: number; link_count: number; broken_link_count: number; orphan_count: number; tag_counts: Record<string, number> }`。
- 要做的事：
  1. `const note_count = notes.length`。
  2. `let link_count = 0`；遍歷 `Object.keys(graph.outgoing)`，`link_count += graph.outgoing[k].length`（即所有 outgoing 邊總數）。
  3. 呼叫 `const { orphans, broken } = findOrphansAndBroken(notes, graph)`（不要重新實作）；`const orphan_count = orphans.length`；`const broken_link_count = broken.length`。
  4. `const tagCounts: Record<string, number> = {}`；遍歷 `notes`，對每個 note 先 `new Set(note.tags)` 去重，再遍歷每個 `tag`：`tagCounts[tag] = (tagCounts[tag] ?? 0) + 1`（同一 note 內重複 tag 只計一次）。
  5. `const tag_counts: Record<string, number> = {}`；遍歷 `Object.keys(tagCounts).sort()`，`tag_counts[k] = tagCounts[k]`（鍵按字母序）。
  6. 返回 `{ note_count, link_count, broken_link_count, orphan_count, tag_counts }`。
- 例子：
  - 輸入 `notes = [{ title: "Home", key: "home", links: [{ target: "Project Alpha", normalized: "project alpha", display: "Alpha" }], tags: ["index"] }, { title: "Project Alpha", key: "project alpha", links: [], tags: [] }]`，`graph = { outgoing: { "home": ["project alpha"], "project alpha": [] }, backlinks: { "home": [], "project alpha": ["home"] } }` -> 輸出 `{ note_count: 2, link_count: 1, broken_link_count: 0, orphan_count: 0, tag_counts: { index: 1 } }`。
  - 輸入 `notes = [{ title: "A", key: "a", links: [{ target: "Missing", normalized: "missing", display: "Missing" }], tags: ["x", "x", "y"] }, { title: "B", key: "b", links: [], tags: ["y"] }]`，`graph = { outgoing: { "a": [], "b": [] }, backlinks: { "a": [], "b": [] } }` -> 輸出 `{ note_count: 2, link_count: 0, broken_link_count: 1, orphan_count: 2, tag_counts: { x: 1, y: 2 } }`。
  - 輸入 `notes = []`，`graph = { outgoing: {}, backlinks: {} }` -> 輸出 `{ note_count: 0, link_count: 0, broken_link_count: 0, orphan_count: 0, tag_counts: {} }`。

---

## Requirement Coverage

- 1: buildVaultGraph
- 2: findOrphansAndBroken
- 3: summarizeVault
