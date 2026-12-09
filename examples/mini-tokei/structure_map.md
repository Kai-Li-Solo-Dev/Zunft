# mini-tokei Structure Map

## 1. Reference Structure
- Peer Reference 1: **`XAMPPRocky/tokei`** (`src/language.rs`, `src/stats.rs`, `src/sort.rs`).
  - Decouples declarative language syntax (`line_comment`, `block_start`, `block_end`, `nested`) from a token-aware state machine (`Normal`, `InString` with `\"` escapes, `InLineComment`, `InBlockComment(depth)`).
  - Classifies each line into `Blank`, `Comment`, or `Code` (mixed code+comment counts as `Code`, never double-counted); `lines = blanks + comments + code`.
- Peer Reference 2: **`git` `.gitignore` matcher** (`git-scm.com/docs/gitignore`).
  - Sequential top-to-bottom evaluation (last match wins), `!` negation, trailing `/` directory-only, leading/middle `/` root-anchored vs basename match anywhere, and parent-directory short-circuit (files inside an ignored parent directory cannot be un-ignored).

## 2. Current Structure
- Fresh 3-language product initialized under `examples/mini-tokei/`; no core implementation code exists yet.

## 3. Target Structure
- **Core Unit 1 (`units/ignore_core`, Go)**: pure stdlib (`path`, `strings`) `.gitignore` matcher (`ParseIgnoreRule`, `MatchRule`, `IsIgnored`).
- **Core Unit 2 (`units/count_core`, Rust)**: pure stdlib declarative syntax lookup + single-line token state machine (`detect_syntax`, `classify_line`, `count_source`).
- **Core Unit 3 (`units/report_core`, TypeScript)**: pure Node.js native `.ts` aggregator and table formatter (`aggregateByLanguage`, `computeTotals`, `formatReport`).
- **Seam Dry-Run (1 real input end-to-end)**:
  - `.gitignore`: `["build/", "*.tmp", "!keep.tmp"]`, paths: `["src/main.rs", "build/keep.rs", "keep.tmp", "drop.tmp"]`
  - Go `IsIgnored`: keeps `"src/main.rs"` and `"keep.tmp"`; ignores `"build/keep.rs"` (parent dir ignored) and `"drop.tmp"`.
  - Rust `detect_syntax("rs")` -> `Some(LangSyntax { name: "Rust", line_comment: "//", block_start: "/*", block_end: "*/", nested: true })`; `count_source("let u = \"https://x\"; // ok\n/* /* nested */ */\n\n", &syn)` -> `FileStats { blanks: 0, comments: 1, code: 1, lines: 2 }` (wait: `str::lines()` drops trailing empty after final `\n`, so 2 non-trailing lines: 1 code + 1 comment = 2 lines).
  - TypeScript `aggregateByLanguage` -> `[{"language": "Rust", "files": 1, "code": 1, "comments": 1, "blanks": 0, "lines": 2, "code_share_bps": 10000}]`, `computeTotals` -> `code: 1`, `formatReport` -> formatted summary table.

## 4. Units
1. `ignore_core` (lang: go | deps: none): Pure Go `.gitignore` rule parser and path matcher with parent-dir invariant
2. `count_core` (lang: rust | deps: none): Pure Rust language syntax lookup and string/comment-aware line counter state machine
3. `report_core` (lang: typescript | deps: none): Pure TypeScript language metrics aggregator, repo totals, and report formatter
