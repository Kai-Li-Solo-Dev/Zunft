# count_core Specification

## Goal
- Provide a pure, deterministic Rust source-line counter state machine inspired by `XAMPPRocky/tokei`.

## Requirements
1. **`detect_syntax(ext: &str) -> Option<LangSyntax>`**: Normalize `ext` by trimming leading `.` and lowercasing. Map `"rs"` to Rust (`//`, `/*`, `*/`, `nested: true`); `"go"` to Go, `"ts"` to TypeScript, `"js"` to JavaScript, `"c"` to C (all `//`, `/*`, `*/`, `nested: false`); `"py"` to Python, `"sh"` to Shell (both `#`, empty block delimiters `""`, `""`, `nested: false`). Return `None` for any unknown extension.
2. **`classify_line(line: &str, syntax: &LangSyntax, block_depth: usize) -> (LineKind, usize)`**: Scan `line` left-to-right with `depth = block_depth`, `in_string = false`, `has_code = false`, `has_comment = false`. If `line.trim().is_empty()` and `block_depth == 0`, return `(LineKind::Blank, 0)`. Otherwise scan bytes/chars: when `in_string`, skip escaped char after `\` (`\"` or `\\`) and exit string on `"`; when `depth > 0`, advance past `syntax.block_end` (decrementing `depth`, setting `has_comment = true`), or if `syntax.nested` and `syntax.block_start` matches, increment `depth` (setting `has_comment = true`); when `depth == 0` and not `in_string`, if `syntax.line_comment` matches -> set `has_comment = true` and stop scanning line; else if `!syntax.block_start.is_empty()` and `syntax.block_start` matches -> increment `depth`, set `has_comment = true`, advance past `block_start`; else if `"` -> set `in_string = true`, `has_code = true`; else if non-whitespace -> set `has_code = true`. Return `(LineKind::Code, depth)` if `has_code`, else `(LineKind::Comment, depth)` if `has_comment || block_depth > 0`, else `(LineKind::Blank, depth)`.
3. **`count_source(source: &str, syntax: &LangSyntax) -> FileStats`**: Iterate over `source.lines()` carrying `block_depth` starting at `0`, calling `classify_line(line, syntax, block_depth)` on each line. Increment `blanks`, `comments`, or `code` accordingly, set `lines = blanks + comments + code`, and return `FileStats`.

## Scope & Boundaries
- Rust 2021 standard library only (`std`), zero external crates, zero unsafe, no unwrap or expect panics.
- Shared types `LangSyntax`, `LineKind`, `FileStats` in `型別.rs`.
- Zero disk/network I/O.
