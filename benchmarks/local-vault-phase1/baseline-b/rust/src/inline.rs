//! Inline parser: code spans, wiki-links, tags, links, strong/emphasis, escapes.
//!
//! Inline content is parsed from text assembled out of one or more source
//! lines (joined by `\n`). A [`SourceMap`] maps offsets in that assembled text
//! back to byte offsets in the original document so that wiki-links and tags
//! keep exact source spans.

use crate::ast::{Inline, Span, Tag, WikiLink};
use std::cell::RefCell;

/// Maps offsets of assembled inline text back to the original source.
#[derive(Debug, Default, Clone)]
pub(crate) struct SourceMap {
    /// `(text_start, src_start, len)` per source line segment, in order.
    segs: Vec<(usize, usize, usize)>,
}

impl SourceMap {
    pub(crate) fn push(&mut self, text_start: usize, src_start: usize, len: usize) {
        self.segs.push((text_start, src_start, len));
    }

    pub(crate) fn to_src(&self, t: usize) -> usize {
        // Last segment starting at or before `t` (segments are sorted, separated by '\n').
        let idx = self.segs.partition_point(|&(ts, _, _)| ts <= t);
        match idx.checked_sub(1).map(|i| self.segs[i]) {
            Some((ts, ss, len)) => ss + (t - ts).min(len),
            None => 0,
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Stop {
    None,
    Strong,
    Emph,
}

/// Upper bound on parser work per inline block; once exhausted, emphasis
/// openers are treated as literal text so pathological input stays linear.
const FUEL: usize = 200_000;

struct Parser<'a> {
    s: &'a str,
    map: &'a SourceMap,
    pos: usize,
    end: usize,
    fuel: usize,
    depth: usize,
    /// For each `[` byte offset, the offset of its matching `]` (usize::MAX if none).
    brackets: &'a [usize],
    memo: &'a RefCell<Memo>,
}

/// Memoised negative/positive search results that keep scanning linear.
#[derive(Default)]
struct Memo {
    /// `(searched_from, next "]]" at or after it)`.
    wiki_close: Option<(usize, Option<usize>)>,
    /// `(run_length, from)`: no closing backtick run of that length after `from`.
    code_fail: Vec<(usize, usize)>,
}

fn match_brackets(s: &str) -> Vec<usize> {
    let b = s.as_bytes();
    let mut out = vec![usize::MAX; b.len()];
    let mut stack = Vec::new();
    let mut i = 0;
    while i < b.len() {
        match b[i] {
            b'\\' => i += 1,
            b'[' => stack.push(i),
            b']' => {
                if let Some(open) = stack.pop() {
                    out[open] = i;
                }
            }
            _ => {}
        }
        i += 1;
    }
    out
}

/// Maximum emphasis nesting depth; deeper openers are literal text.
const MAX_DEPTH: usize = 16;

/// Parse inline content of `text` (whose offsets map to source via `map`).
pub(crate) fn parse_inlines(text: &str, map: &SourceMap) -> Vec<Inline> {
    let brackets = match_brackets(text);
    let memo = RefCell::new(Memo::default());
    let mut p = Parser { s: text, map, pos: 0, end: text.len(), fuel: FUEL, depth: 0, brackets: &brackets, memo: &memo };
    p.parse(Stop::None).0
}

fn flush(text: &mut String, out: &mut Vec<Inline>) {
    if !text.is_empty() {
        out.push(Inline::Text(std::mem::take(text)));
    }
}

fn is_tag_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_' || c == '-' || c == '/'
}

impl<'a> Parser<'a> {
    fn prev_char(&self, at: usize) -> Option<char> {
        self.s[..at].chars().next_back()
    }

    fn char_at(&self, at: usize) -> Option<char> {
        if at >= self.end {
            None
        } else {
            self.s[at..self.end].chars().next()
        }
    }

    fn parse(&mut self, stop: Stop) -> (Vec<Inline>, bool) {
        let mut out = Vec::new();
        let mut text = String::new();
        while self.pos < self.end {
            self.fuel = self.fuel.saturating_sub(1);
            let rest = &self.s[self.pos..self.end];
            let c = rest.chars().next().unwrap();
            match c {
                '\\' => {
                    if let Some(n) = rest[1..].chars().next() {
                        if n.is_ascii_punctuation() {
                            text.push(n);
                            self.pos += 2;
                            continue;
                        }
                    }
                    text.push('\\');
                    self.pos += 1;
                }
                '\n' => {
                    flush(&mut text, &mut out);
                    out.push(Inline::SoftBreak);
                    self.pos += 1;
                }
                '`' => {
                    if let Some((code, next)) = self.code_span() {
                        flush(&mut text, &mut out);
                        out.push(Inline::Code(code));
                        self.pos = next;
                    } else {
                        let n = rest.bytes().take_while(|&b| b == b'`').count();
                        text.push_str(&rest[..n]);
                        self.pos += n;
                    }
                }
                '[' => {
                    if rest.starts_with("[[") {
                        if let Some((w, next)) = self.wiki_link() {
                            flush(&mut text, &mut out);
                            out.push(Inline::WikiLink(w));
                            self.pos = next;
                            continue;
                        }
                    }
                    if let Some((link, next)) = self.link() {
                        flush(&mut text, &mut out);
                        out.push(link);
                        self.pos = next;
                        continue;
                    }
                    text.push('[');
                    self.pos += 1;
                }
                '#' => {
                    if let Some((tag, next)) = self.tag() {
                        flush(&mut text, &mut out);
                        out.push(Inline::Tag(tag));
                        self.pos = next;
                        continue;
                    }
                    text.push('#');
                    self.pos += 1;
                }
                '*' => {
                    let prev_ws = self.prev_char(self.pos).map_or(true, char::is_whitespace);
                    let double = rest.starts_with("**");
                    if stop == Stop::Strong && double && !prev_ws {
                        flush(&mut text, &mut out);
                        self.pos += 2;
                        return (out, true);
                    }
                    if stop == Stop::Emph && !prev_ws {
                        flush(&mut text, &mut out);
                        self.pos += 1;
                        return (out, true);
                    }
                    let width = if double { 2 } else { 1 };
                    let opens = self.fuel > 0
                        && self.depth < MAX_DEPTH
                        && self.char_at(self.pos + width).map_or(false, |n| !n.is_whitespace());
                    if opens {
                        let save = self.pos;
                        self.pos += width;
                        let inner_stop = if double { Stop::Strong } else { Stop::Emph };
                        self.depth += 1;
                        let (children, closed) = self.parse(inner_stop);
                        self.depth -= 1;
                        if closed && !children.is_empty() {
                            flush(&mut text, &mut out);
                            out.push(if double { Inline::Strong(children) } else { Inline::Emph(children) });
                            continue;
                        }
                        self.pos = save;
                    }
                    text.push_str(&rest[..width]);
                    self.pos += width;
                }
                _ => {
                    text.push(c);
                    self.pos += c.len_utf8();
                }
            }
        }
        flush(&mut text, &mut out);
        (out, false)
    }

    /// Code span starting at `self.pos` (a backtick run). Returns content and
    /// the offset after the closing run.
    fn code_span(&self) -> Option<(String, usize)> {
        let b = self.s.as_bytes();
        let n = b[self.pos..self.end].iter().take_while(|&&x| x == b'`').count();
        if self.memo.borrow().code_fail.iter().any(|&(len, from)| len == n && from <= self.pos) {
            return None;
        }
        let mut i = self.pos + n;
        while i < self.end {
            if b[i] == b'`' {
                let m = b[i..self.end].iter().take_while(|&&x| x == b'`').count();
                if m == n {
                    let raw = self.s[self.pos + n..i].replace('\n', " ");
                    let content = if raw.len() >= 2
                        && raw.starts_with(' ')
                        && raw.ends_with(' ')
                        && !raw.chars().all(|c| c == ' ')
                    {
                        raw[1..raw.len() - 1].to_string()
                    } else {
                        raw
                    };
                    return Some((content, i + m));
                }
                i += m;
            } else {
                i += 1;
            }
        }
        if self.end == self.s.len() {
            self.memo.borrow_mut().code_fail.push((n, self.pos));
        }
        None
    }

    fn wiki_link(&self) -> Option<(WikiLink, usize)> {
        let start = self.pos;
        let inner_start = start + 2;
        let close = self.next_wiki_close(inner_start)?;
        if close + 2 > self.end {
            return None;
        }
        let inner = &self.s[inner_start..close];
        if inner.contains('\n') || inner.contains('[') || inner.contains(']') {
            return None;
        }
        let (tpart, dpart) = match inner.find('|') {
            Some(k) => (&inner[..k], Some(&inner[k + 1..])),
            None => (inner, None),
        };
        let raw_target = tpart.trim();
        if raw_target.is_empty() {
            return None;
        }
        let lead = tpart.len() - tpart.trim_start().len();
        let (name, heading) = match raw_target.find('#') {
            Some(h) => (raw_target[..h].trim_end(), Some(raw_target[h + 1..].trim())),
            None => (raw_target, None),
        };
        let heading = heading.filter(|h| !h.is_empty()).map(str::to_string);
        if name.is_empty() && heading.is_none() {
            return None;
        }
        let name_start = inner_start + lead;
        let name_end = name_start + name.len();
        let display = dpart.map(str::trim).filter(|d| !d.is_empty()).map(str::to_string);
        let link = WikiLink {
            target: name.to_string(),
            heading,
            display,
            raw_target: raw_target.to_string(),
            span: Span { start: self.map.to_src(start), end: self.map.to_src(close + 2) },
            target_span: Span { start: self.map.to_src(name_start), end: self.map.to_src(name_end) },
        };
        Some((link, close + 2))
    }

    /// Offset of the next `]]` at or after `from` (memoised; searches the whole text).
    fn next_wiki_close(&self, from: usize) -> Option<usize> {
        if let Some((searched, found)) = self.memo.borrow().wiki_close {
            if searched <= from && found.map_or(true, |f| f >= from) {
                return found;
            }
        }
        let found = self.s[from..].find("]]").map(|k| k + from);
        self.memo.borrow_mut().wiki_close = Some((from, found));
        found
    }

    fn tag(&self) -> Option<(Tag, usize)> {
        if !self.prev_char(self.pos).map_or(true, char::is_whitespace) {
            return None;
        }
        let after = &self.s[self.pos + 1..self.end];
        let len = after
            .char_indices()
            .find(|&(_, c)| !is_tag_char(c))
            .map_or(after.len(), |(i, _)| i);
        let name = after[..len].trim_end_matches('/');
        if name.is_empty() || name.chars().all(|c| c.is_ascii_digit() || c == '/' || c == '-' || c == '_') {
            return None;
        }
        let end = self.pos + 1 + name.len();
        let tag = Tag {
            name: name.to_string(),
            span: Span { start: self.map.to_src(self.pos), end: self.map.to_src(end) },
        };
        Some((tag, end))
    }

    /// Standard inline link `[text](url "optional title")`.
    fn link(&mut self) -> Option<(Inline, usize)> {
        if self.depth >= MAX_DEPTH {
            return None;
        }
        let b = self.s.as_bytes();
        let mut i = self.brackets[self.pos];
        if i == usize::MAX || i >= self.end {
            return None;
        }
        let text_end = i;
        i += 1;
        if i >= self.end || b[i] != b'(' {
            return None;
        }
        i += 1;
        let skip_ws = |mut i: usize| {
            while i < self.end && (b[i] == b' ' || b[i] == b'\t' || b[i] == b'\n') {
                i += 1;
            }
            i
        };
        i = skip_ws(i);
        let url;
        if i < self.end && b[i] == b'<' {
            let close = self.s[i + 1..self.end].find('>')? + i + 1;
            url = self.s[i + 1..close].to_string();
            if url.contains('\n') {
                return None;
            }
            i = close + 1;
        } else {
            let start = i;
            let mut parens = 0i32;
            while i < self.end {
                match b[i] {
                    b' ' | b'\t' | b'\n' => break,
                    b'(' => parens += 1,
                    b')' => {
                        if parens == 0 {
                            break;
                        }
                        parens -= 1;
                    }
                    _ => {}
                }
                i += 1;
            }
            url = self.s[start..i].to_string();
        }
        i = skip_ws(i);
        if i < self.end && (b[i] == b'"' || b[i] == b'\'') {
            let q = b[i] as char;
            let close = self.s[i + 1..self.end].find(q)? + i + 1;
            i = skip_ws(close + 1);
        }
        if i >= self.end || b[i] != b')' {
            return None;
        }
        let mut sub = Parser {
            s: self.s,
            map: self.map,
            pos: self.pos + 1,
            end: text_end,
            fuel: self.fuel,
            depth: self.depth + 1,
            brackets: self.brackets,
            memo: self.memo,
        };
        let (children, _) = sub.parse(Stop::None);
        self.fuel = sub.fuel;
        Some((Inline::Link { url, children }, i + 1))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parse(s: &str) -> Vec<Inline> {
        let mut m = SourceMap::default();
        m.push(0, 0, s.len());
        parse_inlines(s, &m)
    }

    #[test]
    fn parses_strong_and_emph() {
        assert_eq!(
            parse("a **b** *c*"),
            vec![
                Inline::Text("a ".into()),
                Inline::Strong(vec![Inline::Text("b".into())]),
                Inline::Text(" ".into()),
                Inline::Emph(vec![Inline::Text("c".into())]),
            ]
        );
    }

    #[test]
    fn unmatched_delimiters_are_literal() {
        assert_eq!(parse("2 * 3 and **x"), vec![Inline::Text("2 * 3 and **x".into())]);
    }

    #[test]
    fn wiki_link_spans_point_at_source() {
        let s = "see [[ Foo#Bar | baz ]] ok";
        let nodes = parse(s);
        let Inline::WikiLink(w) = &nodes[1] else { panic!("{nodes:?}") };
        assert_eq!(w.target, "Foo");
        assert_eq!(w.heading.as_deref(), Some("Bar"));
        assert_eq!(w.display.as_deref(), Some("baz"));
        assert_eq!(&s[w.target_span.start..w.target_span.end], "Foo");
        assert_eq!(&s[w.span.start..w.span.end], "[[ Foo#Bar | baz ]]");
    }

    #[test]
    fn tags_need_whitespace_before_and_a_non_digit() {
        let nodes = parse("#one x#two #3 (#four) #a/b-c_d.");
        let tags: Vec<_> = nodes
            .iter()
            .filter_map(|n| if let Inline::Tag(t) = n { Some(t.name.clone()) } else { None })
            .collect();
        assert_eq!(tags, vec!["one", "a/b-c_d"]);
    }

    #[test]
    fn pathological_emphasis_terminates() {
        let s = "*a ".repeat(5000);
        let _ = parse(&s);
        let s = "**a *b ".repeat(3000);
        let _ = parse(&s);
        // Unclosed wiki-links, brackets and backticks must not cause quadratic rescans.
        let start = std::time::Instant::now();
        let _ = parse(&"*a **b [[x ` [y ".repeat(40_000));
        assert!(start.elapsed().as_secs() < 5, "inline parsing should stay near-linear");
    }
}
