### aggregateByLanguage
- 拿到：files: FileCount[]
- 交出：LangSummary[]
- 要做的事：Validate files is an array; for each item, validate non-empty trimmed language string and non-negative finite integers blanks, comments, code, lines where lines === blanks + comments + code (throw Error if invalid); group by trimmed language, summing files, blanks, comments, code, lines; compute totalCode as sum of all code; for each language group, compute code_share_bps as totalCode > 0 ? Math.round(code * 10000 / totalCode) : 0; sort by code descending, then language ascending; return [] for empty input.
- 例子：
  - [] -> []
  - [{language: "Rust", blanks: 1, comments: 2, code: 3, lines: 6}] -> [{language: "Rust", files: 1, blanks: 1, comments: 2, code: 3, lines: 6, code_share_bps: 10000}]
  - [{language: "Rust", blanks: 1, comments: 2, code: 3, lines: 6}, {language: "Rust", blanks: 0, comments: 1, code: 2, lines: 3}] -> [{language: "Rust", files: 2, blanks: 1, comments: 3, code: 5, lines: 9, code_share_bps: 10000}]
  - [{language: "Rust", blanks: 1, comments: 2, code: 3, lines: 6}, {language: "Python", blanks: 0, comments: 1, code: 2, lines: 3}] -> [{language: "Rust", files: 1, blanks: 1, comments: 2, code: 3, lines: 6, code_share_bps: 6000}, {language: "Python", files: 1, blanks: 0, comments: 1, code: 2, lines: 3, code_share_bps: 4000}]
- compare：路數 7、巢狀 2、行數 18（勝出：B）

### computeTotals
- 拿到：summaries: LangSummary[]
- 交出：RepoTotals
- 要做的事：Sum files, blanks, comments, code, lines across summaries; set languages = summaries.length.
- 例子：
  - [] -> {files: 0, blanks: 0, comments: 0, code: 0, lines: 0, languages: 0}
  - [{language: "Rust", files: 1, blanks: 1, comments: 2, code: 3, lines: 6, code_share_bps: 10000}] -> {files: 1, blanks: 1, comments: 2, code: 3, lines: 6, languages: 1}
  - [{language: "Rust", files: 1, blanks: 1, comments: 2, code: 3, lines: 6, code_share_bps: 10000}, {language: "Python", files: 1, blanks: 0, comments: 1, code: 2, lines: 3, code_share_bps: 4000}] -> {files: 2, blanks: 1, comments: 3, code: 5, lines: 9, languages: 2}

### formatReport
- 拿到：summaries: LangSummary[], totals: RepoTotals
- 交出：string
- 要做的事：Format header "Language | Files | Code | Comments | Blanks | Share"; for each summary, format row "<language> | <files> | <code> | <comments> | <blanks> | <(s.code_share_bps / 100).toFixed(2) + "%">"; format final row "Total | <totals.files> | <totals.code> | <totals.comments> | <totals.blanks> | <totals.code > 0 ? "100.00%" : "0.00%">"; join rows with newlines.
- 例子：
  - [], {files: 0, blanks: 0, comments: 0, code: 0, lines: 0, languages: 0} -> "Language | Files | Code | Comments | Blanks | Share\nTotal | 0 | 0 | 0 | 0 | 0.00%"
  - [{language: "Rust", files: 1, blanks: 1, comments: 2, code: 3, lines: 6, code_share_bps: 10000}], {files: 1, blanks: 1, comments: 2, code: 3, lines: 6, languages: 1} -> "Language | Files | Code | Comments | Blanks | Share\nRust | 1 | 3 | 2 | 1 | 100.00%\nTotal | 1 | 3 | 2 | 1 | 100.00%"
  - [{language: "Rust", files: 1, blanks: 1, comments: 2, code: 3, lines: 6, code_share_bps: 10000}, {language: "Python", files: 1, blanks: 0, comments: 1, code: 2, lines: 3, code_share_bps: 4000}], {files: 2, blanks: 1, comments: 3, code: 5, lines: 9, languages: 2} -> "Language | Files | Code | Comments | Blanks | Share\nRust | 1 | 3 | 2 | 1 | 60.00%\nPython | 1 | 2 | 1 | 0 | 40.00%\nTotal | 2 | 5 | 3 | 1 | 100.00%"

## Requirement Coverage
- 1: aggregateByLanguage
- 2: computeTotals
- 3: formatReport
