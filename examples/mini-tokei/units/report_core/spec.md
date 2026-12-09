# report_core Specification

## Goal
- Provide a pure, deterministic TypeScript language metrics aggregator and report formatter for `mini-tokei`.

## Requirements
1. **`aggregateByLanguage(files: FileCount[]): LangSummary[]`**: Validate `files` is an array; each item must have non-empty trimmed `language` string and non-negative finite integers `blanks`, `comments`, `code`, `lines` where `lines === blanks + comments + code` (else throw `Error`). Group by trimmed `language`, summing `files` (count of files), `blanks`, `comments`, `code`, `lines`. Compute `code_share_bps` for each language as `totalCode > 0 ? Math.round(code * 10000 / totalCode) : 0`. Sort by `code` descending, then `language` ascending. Return `[]` for empty input.
2. **`computeTotals(summaries: LangSummary[]): RepoTotals`**: Sum `files`, `blanks`, `comments`, `code`, `lines` across `summaries`, and set `languages = summaries.length`.
3. **`formatReport(summaries: LangSummary[], totals: RepoTotals): string`**: Format a clean newline-separated text table with header `"Language | Files | Code | Comments | Blanks | Share"`, one row per language in `summaries` with `Share` formatted as `(s.code_share_bps / 100).toFixed(2) + "%"` (e.g. `"50.00%"`), and a final `"Total | <files> | <code> | <comments> | <blanks> | 100.00%"` row (or `"0.00%"` when `totals.code === 0`).

## Scope & Boundaries
- Pure TypeScript compatible with Node.js native `--experimental-strip-types` (no enums, no namespaces, no external npm imports).
- Shared types `FileCount`, `LangSummary`, `RepoTotals` in `types.ts`.
- Zero disk/network I/O, zero mutation of input arrays or objects.
