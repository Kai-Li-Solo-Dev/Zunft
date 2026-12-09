//! Accurate, std-only source line counting.
//!
//! Every line is classified as exactly one of `blank`, `comment` or `code`
//! (so `lines == blanks + comments + code`):
//! * blank: only whitespace (and not inside a multi-line string literal)
//! * code: contains at least one non-comment, non-whitespace character
//!   (a line mixing code and a comment counts as code only)
//! * comment: everything else (line comments, block comments, the inside
//!   of a multi-line block comment)
//!
//! Comment markers inside string literals are never treated as comments,
//! and backslash escapes (`\"`, `\\`) inside strings are honoured.

/// Comment / string syntax of a language.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Syntax {
    /// Line-comment markers, e.g. `["//"]` or `["#"]`.
    pub line_comments: &'static [&'static str],
    /// Block-comment delimiters, e.g. `[("/*", "*/")]`.
    pub block_comments: &'static [(&'static str, &'static str)],
    /// Whether block comments nest (`/* /* */ */` is one comment), as in Rust.
    pub nested: bool,
    /// String delimiters. Each one may contain backslash escapes.
    pub quotes: &'static [char],
    /// Whether a string literal may continue onto the next line.
    pub multiline_strings: bool,
    /// Treat `'x'` / `'\x'` as a character literal (so `'"'` does not open a
    /// string) while leaving other `'` (e.g. Rust lifetimes) as plain code.
    pub char_literals: bool,
}

/// C-style syntax: `//`, `/* */` (not nested), `"..."` strings.
pub const C_STYLE: Syntax = Syntax {
    line_comments: &["//"],
    block_comments: &[("/*", "*/")],
    nested: false,
    quotes: &['"'],
    multiline_strings: false,
    char_literals: true,
};

/// Rust syntax: like C but block comments nest and strings may span lines.
pub const RUST_STYLE: Syntax = Syntax {
    nested: true,
    multiline_strings: true,
    ..C_STYLE
};

/// JavaScript / TypeScript: C-style plus `'...'` and `` `...` `` strings.
pub const JS_STYLE: Syntax = Syntax {
    quotes: &['"', '\'', '`'],
    char_literals: false,
    ..C_STYLE
};

/// Hash-style syntax: `#` line comments, `"..."` and `'...'` strings.
pub const HASH_STYLE: Syntax = Syntax {
    line_comments: &["#"],
    block_comments: &[],
    nested: false,
    quotes: &['"', '\''],
    multiline_strings: false,
    char_literals: false,
};

/// Per-file (or aggregated) line counts.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Counts {
    pub lines: usize,
    pub code: usize,
    pub comments: usize,
    pub blanks: usize,
}

impl Counts {
    pub fn add(&mut self, other: &Counts) {
        self.lines += other.lines;
        self.code += other.code;
        self.comments += other.comments;
        self.blanks += other.blanks;
    }
}

/// A known language: display name plus syntax.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Language {
    pub name: &'static str,
    pub syntax: Syntax,
}

/// (name, syntax, extensions, exact file names)
const LANGUAGES: &[(&str, Syntax, &[&str], &[&str])] = &[
    ("C", C_STYLE, &["c", "h"], &[]),
    ("C++", C_STYLE, &["cc", "cpp", "cxx", "hh", "hpp", "hxx"], &[]),
    ("C#", C_STYLE, &["cs"], &[]),
    ("Go", C_STYLE, &["go"], &[]),
    ("Java", C_STYLE, &["java"], &[]),
    ("Kotlin", C_STYLE, &["kt", "kts"], &[]),
    ("Swift", C_STYLE, &["swift"], &[]),
    ("Rust", RUST_STYLE, &["rs"], &[]),
    ("JavaScript", JS_STYLE, &["js", "mjs", "cjs", "jsx"], &[]),
    ("TypeScript", JS_STYLE, &["ts", "mts", "cts", "tsx"], &[]),
    ("Python", HASH_STYLE, &["py", "pyi"], &[]),
    ("Ruby", HASH_STYLE, &["rb"], &["Rakefile", "Gemfile"]),
    ("Shell", HASH_STYLE, &["sh", "bash", "zsh"], &[]),
    ("Perl", HASH_STYLE, &["pl", "pm"], &[]),
    ("R", HASH_STYLE, &["r"], &[]),
    ("TOML", HASH_STYLE, &["toml"], &[]),
    ("YAML", HASH_STYLE, &["yml", "yaml"], &[]),
    ("Makefile", HASH_STYLE, &["mk"], &["Makefile", "makefile", "GNUmakefile"]),
    ("Dockerfile", HASH_STYLE, &[], &["Dockerfile"]),
];

/// Detects the language of a path from its file name or extension
/// (extension match is case-insensitive). Returns `None` for unknown files.
pub fn language_for_path(path: &str) -> Option<Language> {
    let file = path.rsplit(['/', '\\']).next().unwrap_or(path);
    for &(name, syntax, _, names) in LANGUAGES {
        if names.contains(&file) {
            return Some(Language { name, syntax });
        }
    }
    let ext = match file.rfind('.') {
        Some(i) if i > 0 => file[i + 1..].to_ascii_lowercase(),
        _ => return None,
    };
    LANGUAGES
        .iter()
        .find(|(_, _, exts, _)| exts.contains(&ext.as_str()))
        .map(|&(name, syntax, _, _)| Language { name, syntax })
}

/// Scanner state that carries across lines.
#[derive(Debug, Default)]
struct State {
    /// Nesting depth of the current block comment (0 = not in one).
    depth: usize,
    /// Index into `block_comments` of the open block comment.
    block: usize,
    /// Open string delimiter, if inside a string literal.
    string: Option<char>,
}

/// Counts the lines of `source` according to `syntax`.
/// Lines are split on `\n`; a trailing `\r` is ignored. A final line without
/// a newline still counts; a trailing newline does not add an extra line.
pub fn count(source: &str, syntax: &Syntax) -> Counts {
    let mut counts = Counts::default();
    let mut st = State::default();
    if source.is_empty() {
        return counts;
    }
    let body = source.strip_suffix('\n').unwrap_or(source);
    for line in body.split('\n') {
        let line = line.strip_suffix('\r').unwrap_or(line);
        counts.lines += 1;
        let started_in_comment = st.depth > 0;
        let started_in_string = st.string.is_some();
        if line.trim().is_empty() {
            if started_in_string {
                counts.code += 1;
            } else {
                counts.blanks += 1;
            }
            continue;
        }
        let (has_code, has_comment) = scan_line(line, syntax, &mut st);
        if !syntax.multiline_strings {
            st.string = None;
        }
        if has_code || started_in_string {
            counts.code += 1;
        } else if has_comment || started_in_comment {
            counts.comments += 1;
        } else {
            counts.code += 1; // unreachable for non-blank lines; be safe
        }
    }
    counts
}

/// Scans one line, updating `st`. Returns (has_code, has_comment).
fn scan_line(line: &str, syn: &Syntax, st: &mut State) -> (bool, bool) {
    let bytes = line.as_bytes();
    let mut has_code = false;
    let mut has_comment = false;
    let mut i = 0;
    while i < bytes.len() {
        let rest = &line[i..];
        if st.depth > 0 {
            has_comment = true;
            let (open, close) = syn.block_comments[st.block];
            if rest.starts_with(close) {
                st.depth -= 1;
                i += close.len();
            } else if syn.nested && rest.starts_with(open) {
                st.depth += 1;
                i += open.len();
            } else {
                i += char_len(rest);
            }
            continue;
        }
        if let Some(q) = st.string {
            has_code = true;
            let c = rest.chars().next().unwrap();
            if c == '\\' {
                i += 1;
                if i < bytes.len() {
                    i += char_len(&line[i..]);
                }
            } else {
                if c == q {
                    st.string = None;
                }
                i += c.len_utf8();
            }
            continue;
        }
        let c = rest.chars().next().unwrap();
        if c.is_whitespace() {
            i += c.len_utf8();
            continue;
        }
        if syn.line_comments.iter().any(|m| rest.starts_with(m)) {
            has_comment = true;
            break;
        }
        if let Some(idx) = syn
            .block_comments
            .iter()
            .position(|(open, _)| rest.starts_with(open))
        {
            has_comment = true;
            st.depth = 1;
            st.block = idx;
            i += syn.block_comments[idx].0.len();
            continue;
        }
        has_code = true;
        if syn.char_literals && c == '\'' {
            if let Some(n) = char_literal_len(rest) {
                i += n;
                continue;
            }
        }
        if syn.quotes.contains(&c) {
            st.string = Some(c);
        }
        i += c.len_utf8();
    }
    (has_code, has_comment)
}

/// If `s` starts with a character literal like `'a'`, `'"'` or `'\''`,
/// returns its byte length.
fn char_literal_len(s: &str) -> Option<usize> {
    let mut it = s.char_indices().skip(1);
    let (_, c) = it.next()?;
    if c == '\\' {
        // escaped: '\n', '\'', '\\', '\x7f', '\u{1F600}' ...
        let (_, _) = it.next()?;
        for (j, ch) in it.take(10) {
            if ch == '\'' {
                return Some(j + 1);
            }
        }
        None
    } else {
        let (j, ch) = it.next()?;
        (ch == '\'').then_some(j + 1)
    }
}

fn char_len(s: &str) -> usize {
    s.chars().next().map_or(1, char::len_utf8)
}
