#[derive(Debug, PartialEq)]
pub enum LineKind {
    Blank,
    Comment,
    Code,
}

#[derive(Debug, PartialEq)]
pub struct LangSyntax {
    pub name: String,
    pub line_comment: String,
    pub block_start: String,
    pub block_end: String,
    pub nested: bool,
}

#[derive(Debug, PartialEq)]
pub struct FileStats {
    pub blanks: usize,
    pub comments: usize,
    pub code: usize,
    pub lines: usize,
}

pub fn detect_syntax(ext: &str) -> Option<LangSyntax> {
    let normalized = ext.trim_start_matches('.').to_lowercase();
    match normalized.as_str() {
        "rs" => Some(LangSyntax {
            name: "Rust".to_string(),
            line_comment: "//".to_string(),
            block_start: "/*".to_string(),
            block_end: "*/".to_string(),
            nested: true,
        }),
        "go" => Some(LangSyntax {
            name: "Go".to_string(),
            line_comment: "//".to_string(),
            block_start: "/*".to_string(),
            block_end: "*/".to_string(),
            nested: false,
        }),
        "ts" => Some(LangSyntax {
            name: "TypeScript".to_string(),
            line_comment: "//".to_string(),
            block_start: "/*".to_string(),
            block_end: "*/".to_string(),
            nested: false,
        }),
        "js" => Some(LangSyntax {
            name: "JavaScript".to_string(),
            line_comment: "//".to_string(),
            block_start: "/*".to_string(),
            block_end: "*/".to_string(),
            nested: false,
        }),
        "c" => Some(LangSyntax {
            name: "C".to_string(),
            line_comment: "//".to_string(),
            block_start: "/*".to_string(),
            block_end: "*/".to_string(),
            nested: false,
        }),
        "py" => Some(LangSyntax {
            name: "Python".to_string(),
            line_comment: "#".to_string(),
            block_start: "".to_string(),
            block_end: "".to_string(),
            nested: false,
        }),
        "sh" => Some(LangSyntax {
            name: "Shell".to_string(),
            line_comment: "#".to_string(),
            block_start: "".to_string(),
            block_end: "".to_string(),
            nested: false,
        }),
        _ => None,
    }
}

pub fn classify_line(line: &str, syntax: &LangSyntax, block_depth: usize) -> (LineKind, usize) {
    let mut depth = block_depth;
    let mut in_string = false;
    let mut has_code = false;
    let mut has_comment = false;

    if line.trim().is_empty() && block_depth == 0 {
        return (LineKind::Blank, 0);
    }

    let mut i = 0usize;
    while i < line.len() {
        let rest = &line[i..];
        let ch = match rest.chars().next() {
            Some(c) => c,
            None => break,
        };

        if in_string {
            if ch == '\\' {
                let mut it = rest.chars();
                it.next();
                match it.next() {
                    Some(n) => i += 1 + n.len_utf8(),
                    None => i += 1,
                }
            } else if ch == '"' {
                in_string = false;
                i += 1;
            } else {
                i += ch.len_utf8();
            }
            continue;
        }

        if depth > 0 {
            if !syntax.block_end.is_empty() && rest.starts_with(&syntax.block_end) {
                depth -= 1;
                has_comment = true;
                i += syntax.block_end.len();
                continue;
            }
            if syntax.nested && !syntax.block_start.is_empty() && rest.starts_with(&syntax.block_start) {
                depth += 1;
                has_comment = true;
                i += syntax.block_start.len();
                continue;
            }
            i += ch.len_utf8();
            continue;
        }

        if !syntax.line_comment.is_empty() && rest.starts_with(&syntax.line_comment) {
            has_comment = true;
            break;
        }
        if !syntax.block_start.is_empty() && rest.starts_with(&syntax.block_start) {
            depth += 1;
            has_comment = true;
            i += syntax.block_start.len();
            continue;
        }
        if ch == '"' {
            in_string = true;
            has_code = true;
        } else if !ch.is_whitespace() {
            has_code = true;
        }
        i += ch.len_utf8();
    }

    if has_code {
        (LineKind::Code, depth)
    } else if has_comment || block_depth > 0 {
        (LineKind::Comment, depth)
    } else {
        (LineKind::Blank, depth)
    }
}

pub fn count_source(source: &str, syntax: &LangSyntax) -> FileStats {
    let mut blanks = 0;
    let mut comments = 0;
    let mut code = 0;
    let mut block_depth = 0;

    for line in source.lines() {
        let (kind, next_depth) = classify_line(line, syntax, block_depth);
        block_depth = next_depth;
        match kind {
            LineKind::Blank => blanks += 1,
            LineKind::Comment => comments += 1,
            LineKind::Code => code += 1,
        }
    }

    let lines = blanks + comments + code;
    FileStats {
        blanks,
        comments,
        code,
        lines,
    }
}
