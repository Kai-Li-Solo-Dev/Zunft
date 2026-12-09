//! Pure-stdlib source line counter.
//!
//! Language syntax is declarative (`LangSyntax`); counting is a small
//! per-line token state machine (`classify_line`) whose state is carried
//! across lines by `count_source`.

/// Declarative comment syntax for a language. An empty string means
/// "this language has no such token".
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LangSyntax {
    pub name: &'static str,
    pub line_comment: &'static str,
    pub block_start: &'static str,
    pub block_end: &'static str,
    pub nested: bool,
}

/// Per-file counts. Invariant: `lines == blanks + comments + code`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct FileStats {
    pub blanks: usize,
    pub comments: usize,
    pub code: usize,
    pub lines: usize,
}

/// Classification of a single line.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LineKind {
    Blank,
    Comment,
    Code,
}

/// State carried from the end of one line to the start of the next.
/// (A line comment always ends at end-of-line, so it never carries over.)
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum LineState {
    #[default]
    Normal,
    /// Inside a `"..."` literal that continues onto the next line.
    InString,
    /// Inside a block comment; depth >= 1 (depth > 1 only when `nested`).
    InBlockComment(u32),
}

const fn c_style(name: &'static str, nested: bool) -> LangSyntax {
    LangSyntax { name, line_comment: "//", block_start: "/*", block_end: "*/", nested }
}

const fn hash_style(name: &'static str) -> LangSyntax {
    LangSyntax { name, line_comment: "#", block_start: "", block_end: "", nested: false }
}

/// Look up language syntax by file extension (case-insensitive, without
/// the leading dot).
pub fn detect_syntax(ext: &str) -> Option<LangSyntax> {
    let ext = ext.trim_start_matches('.').to_ascii_lowercase();
    let syn = match ext.as_str() {
        "rs" => c_style("Rust", true),
        "c" | "h" => c_style("C", false),
        "cc" | "cpp" | "cxx" | "hh" | "hpp" | "hxx" => c_style("C++", false),
        "go" => c_style("Go", false),
        "java" => c_style("Java", false),
        "js" | "mjs" | "cjs" => c_style("JavaScript", false),
        "ts" | "mts" | "cts" => c_style("TypeScript", false),
        "swift" => c_style("Swift", true),
        "py" => hash_style("Python"),
        "sh" | "bash" => hash_style("Shell"),
        "rb" => hash_style("Ruby"),
        "toml" => hash_style("TOML"),
        "yml" | "yaml" => hash_style("YAML"),
        _ => return None,
    };
    Some(syn)
}

/// Convenience: detect syntax from a path's extension.
pub fn detect_syntax_for_path(path: &str) -> Option<LangSyntax> {
    let base = path.rsplit(['/', '\\']).next().unwrap_or(path);
    let (stem, ext) = base.rsplit_once('.')?;
    if stem.is_empty() {
        return None; // dotfile such as ".gitignore"
    }
    detect_syntax(ext)
}

fn tok(bytes: &[u8], i: usize, token: &str) -> bool {
    !token.is_empty() && bytes[i..].starts_with(token.as_bytes())
}

/// Classify one line (without its terminator) given the state at its start.
/// Returns the line's kind and the state at its end.
///
/// Rules: whitespace-only => `Blank` (state unchanged); any code token,
/// including being inside a string literal, => `Code`; otherwise any comment
/// content => `Comment`. Mixed code+comment lines are `Code`.
pub fn classify_line(line: &str, syn: &LangSyntax, state: LineState) -> (LineKind, LineState) {
    if line.trim().is_empty() {
        return (LineKind::Blank, state);
    }
    let b = line.as_bytes();
    let mut i = 0;
    let mut state = state;
    let mut has_code = state == LineState::InString;
    let mut has_comment = matches!(state, LineState::InBlockComment(_));

    while i < b.len() {
        match state {
            LineState::Normal => {
                if tok(b, i, syn.line_comment) {
                    has_comment = true;
                    break; // rest of line is a comment
                } else if tok(b, i, syn.block_start) {
                    has_comment = true;
                    state = LineState::InBlockComment(1);
                    i += syn.block_start.len();
                } else if b[i] == b'"' {
                    has_code = true;
                    state = LineState::InString;
                    i += 1;
                } else if b[i] == b'\'' && (b[i..].starts_with(b"'\"'") || b[i..].starts_with(b"'\\\"'")) {
                    // Character literal containing a double quote: '"' or '\"'.
                    has_code = true;
                    i += if b[i + 1] == b'\\' { 4 } else { 3 };
                } else {
                    if !b[i].is_ascii_whitespace() {
                        has_code = true;
                    }
                    i += 1;
                }
            }
            LineState::InString => {
                if b[i] == b'\\' {
                    i += 2; // skip escaped char (\" or \\ etc.)
                } else {
                    if b[i] == b'"' {
                        state = LineState::Normal;
                    }
                    i += 1;
                }
            }
            LineState::InBlockComment(depth) => {
                if syn.nested && tok(b, i, syn.block_start) {
                    state = LineState::InBlockComment(depth + 1);
                    i += syn.block_start.len();
                } else if tok(b, i, syn.block_end) {
                    state = if depth <= 1 { LineState::Normal } else { LineState::InBlockComment(depth - 1) };
                    i += syn.block_end.len();
                } else {
                    i += 1;
                }
            }
        }
    }

    let kind = if has_code {
        LineKind::Code
    } else if has_comment {
        LineKind::Comment
    } else {
        LineKind::Code
    };
    (kind, state)
}

/// Count a whole source text. Lines are split with `str::lines()`, so `\r\n`
/// is handled and a final trailing newline does not create an extra line.
pub fn count_source(src: &str, syn: &LangSyntax) -> FileStats {
    let mut stats = FileStats::default();
    let mut state = LineState::Normal;
    for line in src.lines() {
        let (kind, next) = classify_line(line, syn, state);
        state = next;
        match kind {
            LineKind::Blank => stats.blanks += 1,
            LineKind::Comment => stats.comments += 1,
            LineKind::Code => stats.code += 1,
        }
        stats.lines += 1;
    }
    stats
}

/// Escape a string for inclusion in a JSON string literal.
pub fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rust() -> LangSyntax {
        detect_syntax("rs").unwrap()
    }
    fn c() -> LangSyntax {
        detect_syntax("c").unwrap()
    }
    fn py() -> LangSyntax {
        detect_syntax("py").unwrap()
    }
    fn fs(blanks: usize, comments: usize, code: usize) -> FileStats {
        FileStats { blanks, comments, code, lines: blanks + comments + code }
    }

    #[test]
    fn detect_syntax_table() {
        assert_eq!(
            detect_syntax("rs"),
            Some(LangSyntax { name: "Rust", line_comment: "//", block_start: "/*", block_end: "*/", nested: true })
        );
        assert_eq!(detect_syntax(".RS").unwrap().name, "Rust");
        assert!(!detect_syntax("c").unwrap().nested);
        let p = detect_syntax("py").unwrap();
        assert_eq!((p.line_comment, p.block_start, p.block_end), ("#", "", ""));
        assert_eq!(detect_syntax("tmp"), None);
        assert_eq!(detect_syntax(""), None);
    }

    #[test]
    fn detect_syntax_for_path_works() {
        assert_eq!(detect_syntax_for_path("src/main.rs").unwrap().name, "Rust");
        assert_eq!(detect_syntax_for_path("a.b/Makefile"), None);
        assert_eq!(detect_syntax_for_path(".gitignore"), None);
        assert_eq!(detect_syntax_for_path("keep.tmp"), None);
    }

    #[test]
    fn classify_basic_lines() {
        let s = rust();
        assert_eq!(classify_line("   \t", &s, LineState::Normal), (LineKind::Blank, LineState::Normal));
        assert_eq!(classify_line("// hi", &s, LineState::Normal), (LineKind::Comment, LineState::Normal));
        assert_eq!(classify_line("let x = 1;", &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        assert_eq!(classify_line("x(); // c", &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        assert_eq!(classify_line("/* a */ x();", &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        assert_eq!(classify_line("/* open", &s, LineState::Normal), (LineKind::Comment, LineState::InBlockComment(1)));
        assert_eq!(classify_line("still */", &s, LineState::InBlockComment(1)), (LineKind::Comment, LineState::Normal));
        assert_eq!(classify_line("end */ x();", &s, LineState::InBlockComment(1)), (LineKind::Code, LineState::Normal));
    }

    #[test]
    fn comment_markers_inside_strings_are_code() {
        let s = rust();
        assert_eq!(classify_line(r#"let u = "https://x";"#, &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        assert_eq!(classify_line(r#"let u = "/* not */";"#, &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        // escaped quote keeps us inside the string
        assert_eq!(classify_line(r#"s = "a\" // b";"#, &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        // escaped backslash ends before the quote
        assert_eq!(classify_line(r#"s = "a\\"; // c"#, &s, LineState::Normal), (LineKind::Code, LineState::Normal));
        // char literal containing a quote does not open a string
        let src = "let q = '\"';\n// comment\n";
        assert_eq!(count_source(src, &s), fs(0, 1, 1));
        let src = "let q = '\\\"';\n// comment\n";
        assert_eq!(count_source(src, &s), fs(0, 1, 1));
    }

    #[test]
    fn multiline_string_carries_state() {
        let s = rust();
        let (k, st) = classify_line(r#"let s = "line one"#, &s, LineState::Normal);
        assert_eq!((k, st), (LineKind::Code, LineState::InString));
        // a line inside a string that looks like a comment is code
        assert_eq!(classify_line("// not a comment", &s, LineState::InString), (LineKind::Code, LineState::InString));
        assert_eq!(classify_line(r#"end";"#, &s, LineState::InString), (LineKind::Code, LineState::Normal));
    }

    #[test]
    fn nested_block_comments_rust_vs_c() {
        let src = "/* /* inner */\nstill comment */\nx();\n";
        assert_eq!(count_source(src, &rust()), fs(0, 2, 1));
        // In C the first */ closes the comment, so line 2 contains code tokens.
        assert_eq!(count_source(src, &c()), fs(0, 1, 2));
        assert_eq!(classify_line("/* /* */", &rust(), LineState::Normal).1, LineState::InBlockComment(1));
        assert_eq!(classify_line("/* /* */", &c(), LineState::Normal).1, LineState::Normal);
    }

    #[test]
    fn blank_line_inside_block_comment_is_blank() {
        assert_eq!(count_source("/*\n\n*/\n", &rust()), fs(1, 2, 0));
    }

    #[test]
    fn hash_style_language() {
        let p = py();
        let src = "# header\nimport os\n\nx = \"# not comment\"  # trailing\nprint('/* not a block */')\n";
        assert_eq!(count_source(src, &p), fs(1, 1, 3));
        assert_eq!(classify_line("    # indented", &p, LineState::Normal).0, LineKind::Comment);
    }

    #[test]
    fn crlf_and_no_trailing_newline() {
        assert_eq!(count_source("a();\r\n// b\r\n\r\nc();", &rust()), fs(1, 1, 2));
        assert_eq!(count_source("", &rust()), fs(0, 0, 0));
    }

    #[test]
    fn utf8_content_is_safe() {
        assert_eq!(count_source("let s = \"héllo // 世界\"; // ünï\n/* 日本 */\n", &rust()), fs(0, 1, 1));
    }

    #[test]
    fn seam_dry_run() {
        let syn = detect_syntax("rs").unwrap();
        let src = "let u = \"https://x\"; // ok\n/* /* nested */ */\n\n";
        // str::lines() yields 3 lines here: the code line, the comment line,
        // and one empty line (only the empty piece *after* the final '\n'
        // is dropped).
        assert_eq!(src.lines().count(), 3);
        let st = count_source(src, &syn);
        assert_eq!(st, FileStats { blanks: 1, comments: 1, code: 1, lines: 3 });
        assert_eq!(st.lines, st.blanks + st.comments + st.code);
        // Without the extra blank line, the structure map's 2-line figure holds.
        assert_eq!(count_source("let u = \"https://x\"; // ok\n/* /* nested */ */\n", &syn), fs(0, 1, 1));
    }

    #[test]
    fn json_escape_works() {
        assert_eq!(json_escape("a\"b\\c\n\u{1}"), "a\\\"b\\\\c\\n\\u0001");
    }
}
