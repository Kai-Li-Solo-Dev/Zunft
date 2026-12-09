# ignore_core Specification

## Goal
- Provide a pure, deterministic Go `.gitignore` rule parser and path matcher for `mini-tokei`.

## Requirements
1. **`ParseIgnoreRule(line string) (IgnoreRule, bool)`**: Trim leading/trailing whitespace. Return `(IgnoreRule{}, false)` if the trimmed line is empty or starts with `#`. Check leading `!` (`Negated = true`, strip `!`). Check trailing `/` (`DirOnly = true`, strip trailing `/`). If the remaining pattern contains `/` (leading or middle), set `Anchored = true` and strip any leading `/`. Return `(IgnoreRule{}, false)` if pattern is empty after stripping; otherwise return `(rule, true)`.
2. **`MatchRule(rule IgnoreRule, relPath string, isDir bool) bool`**: Normalize `relPath` by trimming leading/trailing `/`. If `rule.DirOnly && !isDir`, return `false`. If `rule.Anchored`, match `path.Match(rule.Pattern, relPath)`. Otherwise match `path.Match(rule.Pattern, path.Base(relPath))`. Return `false` on any pattern error.
3. **`IsIgnored(rules []IgnoreRule, relPath string, isDir bool) bool`**: Normalize `relPath` by trimming leading/trailing `/`. First check every parent directory prefix of `relPath` (e.g. for `"a/b/c.txt"`, check `"a"` then `"a/b"` with `isDir=true`): evaluate `rules` top-to-bottom using `MatchRule` (last match wins: `ignored = !r.Negated`); if any parent directory evaluates to ignored, return `true` immediately (Git's rule that files inside an ignored parent directory cannot be un-ignored). Otherwise evaluate `rules` top-to-bottom on `(relPath, isDir)` using `MatchRule` (last match wins) and return the result.

## Scope & Boundaries
- Go standard library only (`path`, `strings`).
- Shared struct `IgnoreRule` in `types.go` (`Pattern string`, `Negated bool`, `DirOnly bool`, `Anchored bool`).
- Zero disk/network I/O.
