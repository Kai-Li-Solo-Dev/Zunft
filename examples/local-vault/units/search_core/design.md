### searchNotes
- 拿到：notes: SearchableNote[], query: string
- 交出：SearchHit[]
- 要做的事：Validate `Array.isArray(notes)` and `typeof query === "string"` (else throw `Error`); Trim and lowercase `query`; Split on whitespace into non-empty tokens; Return `[]` if no tokens; For each note, check if EVERY token appears in `note.title` or `note.body` (case-insensitive); Compute `score`: `+10` for each token in `title`, `+1` for each token in `body`; Return `{ key, title, score }` sorted by `score` descending, then `key` ascending.
- 例子：
  - `searchNotes([{key: "a", title: "Alpha", body: "Beta", tags: []}], "alpha")` -> `[{key: "a", title: "Alpha", score: 10}]`
  - `searchNotes([{key: "a", title: "Alpha", body: "Beta", tags: []}], "beta")` -> `[{key: "a", title: "Alpha", score: 1}]`
  - `searchNotes([{key: "a", title: "Alpha", body: "Beta", tags: []}], "gamma")` -> `[]`
  - `searchNotes([{key: "a", title: "Alpha", body: "Beta", tags: []}], "")` -> `[]`
  - `searchNotes([], "alpha")` -> `[]`
- compare：路數 7、巢狀 2、行數 15（勝出：B）

### filterByTag
- 拿到：notes: SearchableNote[], tag: string
- 交出：SearchableNote[]
- 要做的事：Validate `Array.isArray(notes)` and `typeof tag === "string"` (else throw `Error`); Normalize `tag` by trimming, stripping optional leading `#`, and lowercasing; Return `[]` if empty; Return shallow copies of all notes whose `tags` array (normalized to lowercase) includes the target tag, sorted by `key` ascending.
- 例子：
  - `filterByTag([{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}], "index")` -> `[{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}]`
  - `filterByTag([{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}], "#index")` -> `[{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}]`
  - `filterByTag([{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}], "INDEX")` -> `[{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}]`
  - `filterByTag([{key: "a", title: "Alpha", body: "Beta", tags: ["index"]}], "")` -> `[]`
  - `filterByTag([], "index")` -> `[]`

## Requirement Coverage
- 1: searchNotes
- 2: filterByTag
