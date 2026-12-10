//! Shared low-level lexer used by the renderer, the extractor and the rename
//! refactoring. Keeping one definition of "what is code" and "what is a
//! wiki-link / tag" guarantees the three features always agree.
//!
//! Simplifications compared to full CommonMark (documented on purpose):
//! * code spans never cross a line break;
//! * wiki-link bodies may not contain `[`, `]`, `` ` `` or a line break;
//! * a tag must start at the beginning of a line or after whitespace.

/// An opening code fence: ```` ```lang ```` or `~~~lang`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FenceOpen {
    pub ch: char,
    pub len: usize,
    pub info: String,
}

fn strip_indent(line: &str) -> Option<&str> {
    let spaces = line.bytes().take_while(|b| *b == b' ').count();
    if spaces > 3 {
        None
    } else {
        Some(&line[spaces..])
    }
}

/// Returns the fence description if `line` opens a fenced code block.
pub fn fence_open(line: &str) -> Option<FenceOpen> {
    let line = line.trim_end_matches(['\n', '\r']);
    let rest = strip_indent(line)?;
    let ch = rest.chars().next()?;
    if ch != '`' && ch != '~' {
        return None;
    }
    let len = rest.chars().take_while(|c| *c == ch).count();
    if len < 3 {
        return None;
    }
    let info = rest[len..].trim();
    if ch == '`' && info.contains('`') {
        return None;
    }
    Some(FenceOpen { ch, len, info: info.to_string() })
}

/// Returns true if `line` closes the fence `open`.
pub fn is_fence_close(line: &str, open: &FenceOpen) -> bool {
    let line = line.trim_end_matches(['\n', '\r']);
    let Some(rest) = strip_indent(line) else { return false };
    let len = rest.chars().take_while(|c| *c == open.ch).count();
    len >= open.len && rest[len * open.ch.len_utf8()..].trim().is_empty()
}

/// Kind of a physical source line.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LineKind {
    /// Ordinary Markdown text (inline syntax applies).
    Text,
    /// Part of a fenced code block (opening fence, body or closing fence).
    Code,
}

/// A physical line of the source, including its line terminator.
#[derive(Debug, Clone, Copy)]
pub struct Line<'a> {
    pub start: usize,
    pub text: &'a str,
    pub kind: LineKind,
    /// 1-based line number.
    pub number: usize,
}

/// Splits the source into lines and marks those belonging to fenced code.
/// An unclosed fence extends to the end of the document (CommonMark rule).
pub fn classify_lines(src: &str) -> Vec<Line<'_>> {
    let mut out = Vec::new();
    let mut open: Option<FenceOpen> = None;
    let mut start = 0;
    for (idx, text) in src.split_inclusive('\n').enumerate() {
        let kind = match &open {
            Some(f) => {
                if is_fence_close(text, f) {
                    open = None;
                }
                LineKind::Code
            }
            None => {
                if let Some(f) = fence_open(text) {
                    open = Some(f);
                    LineKind::Code
                } else {
                    LineKind::Text
                }
            }
        };
        out.push(Line { start, text, kind, number: idx + 1 });
        start += text.len();
    }
    out
}

/// Character at byte offset `i` (which must be a char boundary).
pub fn char_at(s: &str, i: usize) -> Option<char> {
    s[i..].chars().next()
}

/// Number of consecutive backticks starting at `i`.
pub fn backtick_run(s: &str, i: usize) -> usize {
    s.as_bytes()[i..].iter().take_while(|b| **b == b'`').count()
}

/// If a code span starts at `i`, returns `(end, raw_content)`.
pub fn code_span_at(s: &str, i: usize) -> Option<(usize, &str)> {
    let n = backtick_run(s, i);
    if n == 0 {
        return None;
    }
    let bytes = s.as_bytes();
    let mut j = i + n;
    while j < bytes.len() {
        match bytes[j] {
            b'\n' => return None,
            b'`' => {
                let m = backtick_run(s, j);
                if m == n {
                    return Some((j + m, &s[i + n..j]));
                }
                j += m;
            }
            _ => j += 1,
        }
    }
    None
}

/// Strips one leading and trailing space from code span content when both
/// are present and the content is not all spaces (CommonMark rule).
pub fn code_span_content(raw: &str) -> &str {
    if raw.len() >= 2 && raw.starts_with(' ') && raw.ends_with(' ') && !raw.trim().is_empty() {
        &raw[1..raw.len() - 1]
    } else {
        raw
    }
}

/// A wiki-link as found in the source.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RawWikiLink {
    /// Link target as written (trimmed, without `#fragment`).
    pub target: String,
    /// Optional heading / block fragment after `#`.
    pub fragment: Option<String>,
    /// Optional alias after `|`.
    pub display: Option<String>,
}

/// If a wiki-link starts at `i`, returns `(end, link)`.
pub fn wikilink_at(s: &str, i: usize) -> Option<(usize, RawWikiLink)> {
    if !s[i..].starts_with("[[") {
        return None;
    }
    let body_start = i + 2;
    let rel = s[body_start..].find("]]")?;
    let body = &s[body_start..body_start + rel];
    if body.contains(['[', ']', '`', '\n']) {
        return None;
    }
    let (left, display) = match body.find('|') {
        Some(p) => (&body[..p], Some(body[p + 1..].trim().to_string())),
        None => (body, None),
    };
    let (target, fragment) = match left.find('#') {
        Some(p) => (&left[..p], Some(left[p + 1..].trim().to_string())),
        None => (left, None),
    };
    let target = target.trim();
    if target.is_empty() {
        return None;
    }
    let display = display.filter(|d| !d.is_empty());
    let fragment = fragment.filter(|f| !f.is_empty());
    Some((body_start + rel + 2, RawWikiLink { target: target.to_string(), fragment, display }))
}

fn is_tag_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_' || c == '-' || c == '/'
}

/// If a `#tag` starts at `i` (with `prev` the preceding char on the line),
/// returns `(end, tag_as_written_without_hash)`.
pub fn tag_at(s: &str, i: usize, prev: Option<char>) -> Option<(usize, &str)> {
    if !s[i..].starts_with('#') {
        return None;
    }
    if let Some(p) = prev {
        if !p.is_whitespace() {
            return None;
        }
    }
    let start = i + 1;
    let len: usize = s[start..].chars().take_while(|c| is_tag_char(*c)).map(char::len_utf8).sum();
    let name = s[start..start + len].trim_end_matches('/');
    if name.is_empty() || name.chars().all(|c| c.is_ascii_digit()) {
        return None;
    }
    Some((start + name.len(), name))
}

/// Backslash escape: returns the escaped char if `\` at `i` escapes ASCII punctuation.
pub fn escape_at(s: &str, i: usize) -> Option<char> {
    if !s[i..].starts_with('\\') {
        return None;
    }
    char_at(s, i + 1).filter(|c| c.is_ascii_punctuation())
}

/// Lexical event emitted by [`walk`]. Ranges are absolute byte offsets.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Event<'a> {
    WikiLink { start: usize, end: usize, line: usize, link: RawWikiLink },
    Tag { start: usize, end: usize, line: usize, name: &'a str },
}

/// Walks all non-code text of a document and reports wiki-links and tags,
/// skipping fenced code blocks, inline code spans and backslash escapes.
pub fn walk<'a>(src: &'a str, mut f: impl FnMut(Event<'a>)) {
    for line in classify_lines(src) {
        if line.kind == LineKind::Code {
            continue;
        }
        let s = line.text;
        let mut i = 0;
        let mut prev: Option<char> = None;
        while i < s.len() {
            let c = char_at(s, i).unwrap();
            if let Some(e) = escape_at(s, i) {
                i += 1 + e.len_utf8();
                prev = Some(e);
                continue;
            }
            if c == '`' {
                match code_span_at(s, i) {
                    Some((end, _)) => i = end,
                    None => i += backtick_run(s, i),
                }
                prev = Some('`');
                continue;
            }
            if c == '[' {
                if let Some((end, link)) = wikilink_at(s, i) {
                    f(Event::WikiLink { start: line.start + i, end: line.start + end, line: line.number, link });
                    i = end;
                    prev = Some(']');
                    continue;
                }
            }
            if c == '#' {
                if let Some((end, name)) = tag_at(s, i, prev) {
                    f(Event::Tag { start: line.start + i, end: line.start + end, line: line.number, name });
                    prev = char_at(s, end - 1);
                    i = end;
                    continue;
                }
            }
            prev = Some(c);
            i += c.len_utf8();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fences_are_classified() {
        let src = "a\n```rs\n[[x]]\n```\nb\n";
        let kinds: Vec<_> = classify_lines(src).iter().map(|l| l.kind).collect();
        use LineKind::*;
        assert_eq!(kinds, vec![Text, Code, Code, Code, Text]);
    }

    #[test]
    fn closing_fence_must_be_long_enough() {
        let src = "````\n```\nstill code\n````\nout\n";
        let kinds: Vec<_> = classify_lines(src).iter().map(|l| l.kind).collect();
        assert_eq!(kinds.last(), Some(&LineKind::Text));
        assert_eq!(kinds[2], LineKind::Code);
    }

    #[test]
    fn code_span_matching() {
        assert_eq!(code_span_at("``a`b``", 0), Some((7, "a`b")));
        assert_eq!(code_span_at("`open", 0), None);
        assert_eq!(code_span_at("`a\nb`", 0), None);
    }

    #[test]
    fn wikilink_parts() {
        let (end, l) = wikilink_at("[[Note#Head|Alias]] x", 0).unwrap();
        assert_eq!(end, 19);
        assert_eq!(l.target, "Note");
        assert_eq!(l.fragment.as_deref(), Some("Head"));
        assert_eq!(l.display.as_deref(), Some("Alias"));
        assert!(wikilink_at("[[ ]]", 0).is_none());
        assert!(wikilink_at("[[a`b]]", 0).is_none());
    }

    #[test]
    fn tag_rules() {
        assert_eq!(tag_at("#rust-lang!", 0, None), Some((10, "rust-lang")));
        assert_eq!(tag_at("#123", 0, None), None);
        assert_eq!(tag_at("#a", 0, Some('x')), None);
        assert_eq!(tag_at("# heading", 0, None), None);
        assert_eq!(tag_at("#a/b/", 0, None), Some((4, "a/b")));
    }
}
