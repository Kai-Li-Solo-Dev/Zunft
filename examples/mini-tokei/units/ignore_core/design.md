### ParseIgnoreRule
- 拿到：`line string`
- 交出：`IgnoreRule`
- 要做的事：Trim leading/trailing whitespace with `strings.TrimSpace`; if empty or starts with `#`, return `IgnoreRule{}` (`Valid: false`); check leading `!` (`Negated = true`, strip `!`); check trailing `/` (`DirOnly = true`, strip trailing `/`); if remaining pattern contains `/`, set `Anchored = true` and strip leading `/`; if pattern is empty, return `IgnoreRule{}`; otherwise set `Pattern = s`, `Valid = true`, and return `rule`.
- 例子：
  - `"# comment"` -> `IgnoreRule{}`
  - `"  !keep/  "` -> `IgnoreRule{Pattern: "keep", Negated: true, DirOnly: true, Valid: true}`
  - `"build/"` -> `IgnoreRule{Pattern: "build", DirOnly: true, Valid: true}`
  - `"/src/*.go"` -> `IgnoreRule{Pattern: "src/*.go", Anchored: true, Valid: true}`

### MatchRule
- 拿到：`rule IgnoreRule, relPath string, isDir bool`
- 交出：`bool`
- 要做的事：Trim leading/trailing `/` from `relPath`; if `!rule.Valid` or `(rule.DirOnly && !isDir)` return `false`; if `rule.Anchored`, call `ok, err := path.Match(rule.Pattern, relPath)` and return `err == nil && ok`; else call `ok, err := path.Match(rule.Pattern, path.Base(relPath))` and return `err == nil && ok`.
- 例子：
  - `IgnoreRule{Pattern: "*.go", Valid: true}, "src/main.go", false` -> `true`
  - `IgnoreRule{Pattern: "build", DirOnly: true, Valid: true}, "build", true` -> `true`
  - `IgnoreRule{Pattern: "src/*.go", Anchored: true, Valid: true}, "src/main.go", false` -> `true`

### IsIgnored
- 拿到：`rules []IgnoreRule, relPath string, isDir bool`
- 交出：`bool`
- 要做的事：Trim leading/trailing `/` from `relPath`; split into segments; for each parent directory prefix (e.g. `"a"`, `"a/b"` for `"a/b/c.txt"`), evaluate all `rules` top-to-bottom via `MatchRule(r, prefix, true)` (if matched set `ignored = !r.Negated`); if any parent directory evaluates to `ignored == true`, return `true` immediately; otherwise evaluate all `rules` top-to-bottom via `MatchRule(r, relPath, isDir)` (if matched set `ignored = !r.Negated`) and return `ignored`.
- 例子：
  - `[]IgnoreRule{{Pattern: "build", DirOnly: true, Valid: true}, {Pattern: "build/keep.rs", Negated: true, Anchored: true, Valid: true}}, "build/keep.rs", false` -> `true`
  - `[]IgnoreRule{{Pattern: "*.tmp", Valid: true}, {Pattern: "keep.tmp", Negated: true, Valid: true}}, "keep.tmp", false` -> `false`

## Requirement Coverage
- 1: ParseIgnoreRule
- 2: MatchRule
- 3: IsIgnored
