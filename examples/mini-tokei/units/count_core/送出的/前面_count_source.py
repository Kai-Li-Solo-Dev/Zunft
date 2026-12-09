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
