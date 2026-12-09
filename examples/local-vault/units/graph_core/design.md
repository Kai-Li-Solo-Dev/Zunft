### buildVaultGraph
- 拿到：notes: ParsedNote[]
- 交出：VaultGraph
- 要做的事：Validate notes is array of objects with non-empty key, title, links, tags; throw Error if invalid; for each note, deduplicate and sort outgoing[key] (keep all targets); populate backlinks[target] for every existing note key (deduplicated, sorted); ensure every key has entry in both outgoing and backlinks (even if empty); return { outgoing, backlinks }
- 例子：
  - Input: [{ key: "a", title: "A", links: ["b"], tags: [] }, { key: "b", title: "B", links: [], tags: [] }]
  - Output: { outgoing: { a: ["b"], b: [] }, backlinks: { a: [], b: ["a"] } }
  - Edge: Empty notes array -> Error
  - Edge: Invalid note -> Error
- compare：路數 4、巢狀 0、行數 14（勝出：B）

### findOrphansAndBroken
- 拿到：notes: ParsedNote[], graph: VaultGraph
- 交出：{ orphans: string[]; broken: BrokenLink[] }
- 要做的事：Find orphans where outgoing[key].length === 0 and backlinks[key].length === 0 (sorted); find broken links where target not in existing note keys (sorted by source, then target); return { orphans, broken }
- 例子：
  - Input: [{ key: "a", title: "A", links: ["b"], tags: [] }, { key: "b", title: "B", links: [], tags: [] }], { outgoing: { a: ["b"], b: [] }, backlinks: { a: [], b: ["a"] } }
  - Output: { orphans: [], broken: [] }
  - Edge: Orphan note -> ["c"]
  - Edge: Broken link -> [{ source: "a", target: "c" }]

### summarizeVault
- 拿到：notes: ParsedNote[], graph: VaultGraph
- 交出：VaultSummary
- 要做的事：Compute note_count (notes.length); link_count (sum outgoing lengths); broken_link_count (from findOrphansAndBroken.broken.length); orphan_count (from findOrphansAndBroken.orphans.length); tag_counts (count tags per note, sorted keys); return { note_count, link_count, broken_link_count, orphan_count, tag_counts }
- 例子：
  - Input: [{ key: "a", title: "A", links: ["b"], tags: ["index"] }, { key: "b", title: "B", links: [], tags: [] }], { outgoing: { a: ["b"], b: [] }, backlinks: { a: [], b: ["a"] } }
  - Output: { note_count: 2, link_count: 1, broken_link_count: 0, orphan_count: 0, tag_counts: { index: 1 } }
  - Edge: Empty notes -> { note_count: 0, link_count: 0, broken_link_count: 0, orphan_count: 0, tag_counts: {} }

## Requirement Coverage
- 1: buildVaultGraph
- 2: findOrphansAndBroken
- 3: summarizeVault
