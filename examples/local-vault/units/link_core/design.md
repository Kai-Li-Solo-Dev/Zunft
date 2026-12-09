# link_core Design

### normalize_note_key
- 拿到：raw: &str
- 交出：String
- 要做的事：Trim whitespace; strip `.md` suffix (case-insensitive); collapse internal whitespace to single spaces; lowercase.
- 例子：
  - `" Home.md "` -> `"home"`
  - `"Project Alpha.MD"` -> `"project alpha"`
  - `"notes/2023"` -> `"notes/2023"`

### extract_links_and_tags
- 拿到：source: &str
- 交出：NoteMeta
- 要做的事：Skip fenced code blocks (lines starting with ``` ``` ```) and inline code spans (``` `...` ```); extract all `[[target]]` and `[[target|display]]` wiki-links (normalize target, trim target/display, skip empty targets); extract all `#tag` tokens (preceded by start-of-line or whitespace, tag chars ASCII alphanumeric, `_`, `-`, `/`, lowercase, deduplicated sorted); return NoteMeta { links, tags }.
- 例子：
  - `"See [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```"` -> `NoteMeta { links: [WikiLink { target: "Project Alpha", normalized: "project alpha", display: "Alpha" }], tags: ["index"] }`
  - `"[[target]] #tag1 #tag1"` -> `NoteMeta { links: [WikiLink { target: "target", normalized: "target", display: "target" }], tags: ["tag1"] }`
- compare：路數 8、巢狀 3、行數 32（勝出：B）

### rewrite_renamed_links
- 拿到：source: &str, old_title: &str, new_title: &str
- 交出：String
- 要做的事：Normalize old_title; rewrite every `[[target]]` -> `[[new_title]]` and `[[target|alias]]` -> `[[new_title|alias]]` where normalized target == normalized old_title; strictly leave fenced code blocks and inline code spans untouched; preserve all other text and newlines verbatim.
- 例子：
  - `"[[Project Alpha|Alpha]]\n```\n[[Ignored]]\n```"`, `"Project Alpha"`, `"Beta"` -> `"[[Beta|Alpha]]\n```\n[[Ignored]]\n```"`
  - `"[[target]]"`, `"target"`, `"new"` -> `"[[new]]"`
- compare：路數 6、巢狀 1、行數 35（勝出：B）

## Requirement Coverage
- 1: normalize_note_key
- 2: extract_links_and_tags
- 3: rewrite_renamed_links
