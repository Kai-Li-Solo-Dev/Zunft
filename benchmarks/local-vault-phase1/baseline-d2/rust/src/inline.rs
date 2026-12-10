//! Line-level inline tokenizer. Code spans are split out first so that
//! wiki-links and tags inside them are never seen by callers. Code spans and
//! wiki-links are handled per line (they do not cross newlines).

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiSpan<'a> {
    /// Byte offset of the opening `[[` within the line.
    pub start: usize,
    /// Byte offset just past the closing `]]`.
    pub end: usize,
    /// Trimmed target, without `#anchor` and `|alias`.
    pub target: &'a str,
    /// Raw text after `#`, if present.
    pub anchor: Option<&'a str>,
    /// Raw text after `|`, if present.
    pub alias: Option<&'a str>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Segment<'a> {
    Text { start: usize, text: &'a str },
    Code { text: &'a str },
    Wiki(WikiSpan<'a>),
}

/// Split one line into plain text, code spans and wiki-links.
pub fn segments(line: &str) -> Vec<Segment<'_>> {
    let b = line.as_bytes();
    let mut out = Vec::new();
    let mut text_start = 0usize;
    let mut i = 0usize;
    while i < b.len() {
        if b[i] == b'`' {
            let run = run_len(b, i, b'`');
            if let Some(close) = find_backtick_run(b, i + run, run) {
                push_text(&mut out, line, text_start, i);
                out.push(Segment::Code { text: &line[i + run..close] });
                i = close + run;
                text_start = i;
            } else {
                i += run;
            }
        } else if b[i] == b'[' && b.get(i + 1) == Some(&b'[') {
            if let Some(span) = wiki_at(line, i) {
                push_text(&mut out, line, text_start, i);
                let end = span.end;
                out.push(Segment::Wiki(span));
                i = end;
                text_start = i;
            } else {
                i += 1;
            }
        } else {
            i += 1;
        }
    }
    push_text(&mut out, line, text_start, b.len());
    out
}

/// Extract `#tag` occurrences from the plain-text parts of a line.
/// Tags are lowercased and returned without the leading `#`.
/// A tag must start at a boundary (line start, whitespace or `(,;!?`) and
/// must contain at least one character that is not a digit.
pub fn extract_tags(line: &str) -> Vec<String> {
    let mut tags = Vec::new();
    for seg in segments(line) {
        let Segment::Text { start, text } = seg else { continue };
        for (j, &c) in text.as_bytes().iter().enumerate() {
            if c != b'#' {
                continue;
            }
            let abs = start + j;
            let boundary_ok = match line[..abs].chars().next_back() {
                None => true,
                Some(p) => p.is_whitespace() || matches!(p, '(' | ',' | ';' | '!' | '?'),
            };
            if !boundary_ok {
                continue;
            }
            let body: String = text[j + 1..]
                .chars()
                .take_while(|ch| ch.is_alphanumeric() || matches!(ch, '_' | '-' | '/'))
                .collect();
            let tag = body.trim_end_matches('/');
            let starts_ok = tag.chars().next().map_or(false, |ch| ch.is_alphanumeric() || ch == '_');
            if starts_ok && tag.chars().any(|ch| !ch.is_ascii_digit()) {
                tags.push(tag.to_lowercase());
            }
        }
    }
    tags
}

fn push_text<'a>(out: &mut Vec<Segment<'a>>, line: &'a str, start: usize, end: usize) {
    if start < end {
        out.push(Segment::Text { start, text: &line[start..end] });
    }
}

fn run_len(b: &[u8], from: usize, c: u8) -> usize {
    b[from..].iter().take_while(|&&x| x == c).count()
}

/// Find the start of a backtick run of exactly `n` backticks at or after `from`.
fn find_backtick_run(b: &[u8], from: usize, n: usize) -> Option<usize> {
    let mut j = from;
    while j < b.len() {
        if b[j] == b'`' {
            let r = run_len(b, j, b'`');
            if r == n {
                return Some(j);
            }
            j += r;
        } else {
            j += 1;
        }
    }
    None
}

/// Parse `[[target#anchor|alias]]` starting at byte `start` (which points at `[[`).
fn wiki_at(line: &str, start: usize) -> Option<WikiSpan<'_>> {
    let rest = &line[start + 2..];
    let close = rest.find("]]")?;
    let inner = &rest[..close];
    if inner.is_empty() {
        return None;
    }
    let (head, alias) = match inner.find('|') {
        Some(p) => (&inner[..p], Some(&inner[p + 1..])),
        None => (inner, None),
    };
    let (target_part, anchor) = match head.find('#') {
        Some(p) => (&head[..p], Some(&head[p + 1..])),
        None => (head, None),
    };
    let target = target_part.trim();
    if target.is_empty() {
        return None;
    }
    Some(WikiSpan { start, end: start + 2 + close + 2, target, anchor, alias })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn code_spans_hide_wikilinks() {
        let segs = segments("a `[[x]]` [[y|z]]");
        assert!(matches!(segs[1], Segment::Code { text: "[[x]]" }));
        match &segs[3] {
            Segment::Wiki(w) => {
                assert_eq!(w.target, "y");
                assert_eq!(w.alias, Some("z"));
                assert_eq!(w.start, 10);
            }
            other => panic!("expected wiki, got {:?}", other),
        }
    }

    #[test]
    fn unmatched_backticks_are_text() {
        let segs = segments("a ` b");
        assert_eq!(segs, vec![Segment::Text { start: 0, text: "a ` b" }]);
    }

    #[test]
    fn wiki_anchor_and_empty_target() {
        match &segments("[[Note#Sec|x]]")[0] {
            Segment::Wiki(w) => {
                assert_eq!(w.target, "Note");
                assert_eq!(w.anchor, Some("Sec"));
            }
            other => panic!("{:?}", other),
        }
        assert!(matches!(segments("[[ ]]")[0], Segment::Text { .. }));
    }

    #[test]
    fn tags_respect_boundaries_and_digits() {
        assert_eq!(extract_tags("#Project text#no #2024 #a/b-c"), vec!["project", "a/b-c"]);
        assert!(extract_tags("# Heading only").is_empty());
        assert_eq!(extract_tags("`#code` (#paren)"), vec!["paren".to_string()]);
    }
}
