### detect_syntax
- 拿到：ext: &str
- 交出：Option<LangSyntax>
- 要做的事：trim leading '.' from ext; lowercase ext; lookup syntax by ext: "rs" -> Rust ("//", "/*", "*/", nested: true), "go" -> Go, "ts" -> TypeScript, "js" -> JavaScript, "c" -> C (all "//", "/*", "*/", nested: false), "py" -> Python, "sh" -> Shell (both "#", "", "", nested: false); return None for unknown ext
- 例子：
  - detect_syntax("rs") -> Some(LangSyntax { name: "Rust", line_comment: "//", block_start: "/*", block_end: "*/", nested: true })
  - detect_syntax(".RS") -> Some(LangSyntax { name: "Rust", line_comment: "//", block_start: "/*", block_end: "*/", nested: true })
  - detect_syntax("foo") -> None

### classify_line
- 拿到：line: &str, syntax: &LangSyntax, block_depth: usize
- 交出：(LineKind, usize)
- 要做的事：initialize depth = block_depth, in_string = false, has_code = false, has_comment = false; if line.trim().is_empty() && block_depth == 0, return (LineKind::Blank, 0); scan line left-to-right: when in_string, skip escaped char after \ and exit string on "; when depth > 0, advance past syntax.block_end (decrement depth, set has_comment = true) or if syntax.nested and syntax.block_start matches, increment depth (set has_comment = true); when depth == 0 and not in_string, if syntax.line_comment matches -> set has_comment = true and stop scanning line; else if !syntax.block_start.is_empty() and syntax.block_start matches -> increment depth, set has_comment = true, advance past block_start; else if " -> set in_string = true, has_code = true; else if non-whitespace -> set has_code = true; return (LineKind::Code, depth) if has_code, else (LineKind::Comment, depth) if has_comment || block_depth > 0, else (LineKind::Blank, depth)
- 例子：
  - classify_line("let u = \"https://x\"; // ok", &rust_syntax, 0) -> (LineKind::Code, 0)
  - classify_line("/* /* nested */ */", &rust_syntax, 1) -> (LineKind::Comment, 0)
  - classify_line("", &rust_syntax, 0) -> (LineKind::Blank, 0)

### count_source
- 拿到：source: &str, syntax: &LangSyntax
- 交出：FileStats
- 要做的事：initialize blanks = 0, comments = 0, code = 0, block_depth = 0; for each line in source.lines(): call classify_line(line, syntax, block_depth), update block_depth, increment blanks/comments/code based on LineKind; set lines = blanks + comments + code; return FileStats
- 例子：
  - count_source("let u = \"https://x\"; // ok\n/* /* nested */ */\n\n", &rust_syntax) -> FileStats { blanks: 1, comments: 1, code: 1, lines: 3 }

## Requirement Coverage
- 1: detect_syntax
- 2: classify_line
- 3: count_source
