## Shared Types (in 型別.rs)
- `WikiLink { target: String, normalized: String, display: String }`
- `NoteMeta { links: Vec<WikiLink>, tags: Vec<String> }`
- Both derive `Debug`, `Clone`, `PartialEq`, `Eq`, `Default`.

### normalize_note_key
- 拿到：raw: &str
- 交出：String
- 要做的事：1) let `t = raw.trim()`; 2) if `t.to_lowercase().ends_with(".md")`, remove exactly the last 3 bytes from `t` once (case-insensitive `.md` suffix); 3) collapse all internal whitespace runs by `t.split_whitespace().collect::<Vec<_>>().join(" ")`; 4) return that string lowercased with `to_lowercase()`.
- 例子：
```text
normalize_note_key("  Project   Alpha.MD ") -> "project alpha"
normalize_note_key("A.md.md") -> "a.md"          // only one suffix stripped
normalize_note_key("  ") -> ""
normalize_note_key(".MD") -> ""
normalize_note_key("Foo\tBar") -> "foo bar"
```

### extract_links_and_tags
- 拿到：source: &str
- 交出：NoteMeta
- 要做的事：採用扁平寫法（保持 `路數 <= 10、巢狀 <= 3、行數 <= 40`）：1) 用 `in_fence` 走訪 `source.lines()`，遇 `l.trim_start().starts_with("```")` 切換 `in_fence`，只保留圍欄外行；2) 對保留行以 `` ` `` 切分，只處理偶數段（忽略反引號內行內碼）；3) 偶數段用 `split("[[").skip(1)` 與 `split_once("]]")` 抽取 `WikiLink`（`split_once('|')`，略過空 target，`normalized = normalize_note_key(&target)`，無 `|` 時 `display = target`）；4) 偶數段（首段或空白開頭段）用 `split_whitespace()` 抽取 `#` 開頭的 ASCII 英數/`_`/`-`/`/` 標籤，小寫後進 `BTreeSet` 去重排序；5) 回傳 `NoteMeta { links, tags }`。
- 例子：
```text
extract_links_and_tags("# Home\nSee [[Project Alpha|Alpha]] #index\n`[[Ignored]] #nope`\n```\n[[Ignored]] #nope\n```")
-> NoteMeta {
     links: [WikiLink { target: "Project Alpha", normalized: "project alpha", display: "Alpha" }],
     tags: ["index"]
   }

extract_links_and_tags("[[ |Alias]] [[Foo|]] [[Bar]]")
-> NoteMeta {
     links: [
       WikiLink { target: "Foo", normalized: "foo", display: "" },
       WikiLink { target: "Bar", normalized: "bar", display: "Bar" }
     ],
     tags: []
   }

extract_links_and_tags("`[[Ignored]] #nope` [[Beta]] #tag #Tag #tag/sub\nfoo#no #yes! #a-b/c_1")
-> NoteMeta {
     links: [WikiLink { target: "Beta", normalized: "beta", display: "Beta" }],
     tags: ["a-b/c_1", "tag", "tag/sub", "yes"]
   }
```
- compare：路數 8、巢狀 3、行數 32（勝出：B）

### rewrite_renamed_links
- 拿到：source: &str, old_title: &str, new_title: &str
- 交出：String
- 要做的事：採用扁平寫法（保持 `路數 <= 10、巢狀 <= 3、行數 <= 40`）：1) 計算 `old_norm = normalize_note_key(old_title)`、`in_fence = false`；2) 用 `source.split_inclusive('\n')` 完整保留換行；遇 `l.trim_start().starts_with("```")` 切換 `in_fence` 並原樣保留該行，若 `in_fence` 為真亦原樣保留；3) 非圍欄行以 `` ` `` 切分再以 `` ` `` 接回，奇數段（行內碼）原樣保留，偶數段以 `split("[[")` + `fold` 掃描每個 `split_once("]]")`：將內容以第一個 `|` 分為 `(t, alias)`，若 `normalize_note_key(t.trim()) == old_norm` 則替換為 `[[new_title]]` 或 `[[new_title|alias]]`（`new_title` 與 `alias` 均原樣保留），否則保持原 `[[...]]`；4) 串接回傳。
- 例子：
```text
rewrite_renamed_links(
  "# Home\nSee [[Project Alpha|Alpha]] #index\n`[[Project Alpha|Code]]`\n```\n[[Project Alpha]] #nope\n```\n[[ Project Alpha | Alpha ]] [[Other]]",
  " project   alpha.md ",
  "Beta"
)
-> "# Home\nSee [[Beta|Alpha]] #index\n`[[Project Alpha|Code]]`\n```\n[[Project Alpha]] #nope\n```\n[[Beta| Alpha ]] [[Other]]"

rewrite_renamed_links("[[Other]] [[Project Alpha]]", "project alpha.md", "Beta")
-> "[[Other]] [[Beta]]"

rewrite_renamed_links("[[ Project Alpha ]]", "Project Alpha", "Beta")
-> "[[Beta]]"
```
- compare：路數 6、巢狀 1、行數 35（勝出：B）

## Requirement Coverage
- 1: normalize_note_key
- 2: extract_links_and_tags (calls normalize_note_key)
- 3: rewrite_renamed_links (calls normalize_note_key)
