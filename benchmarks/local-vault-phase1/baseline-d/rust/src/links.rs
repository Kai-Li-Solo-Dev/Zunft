//! Wiki-link and tag extraction.
//!
//! `[[target]]`, `[[target|alias]]`, `[[target#anchor]]` and `#tag`. Fenced code
//! and inline code spans are masked first, so nothing inside them matches.
//! Positions are byte offsets into the original source; `line` is 1-based.

use std::ops::Range;

use crate::scan::mask_code;

/// A wiki-link as parsed from a single `[[...]]` region.
/// `title_range` is relative to the start of the `[[` token.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ParsedWikiLink {
    pub target: String,
    pub anchor: Option<String>,
    pub alias: Option<String>,
    pub title_range: Range<usize>,
}

/// A wiki-link found in a document. Offsets are absolute byte positions.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiLink {
    pub target: String,
    pub anchor: Option<String>,
    pub alias: Option<String>,
    pub start: usize,
    pub end: usize,
    pub title_start: usize,
    pub title_end: usize,
    pub line: usize,
}

/// A `#tag` found in a document. `name` is lowercased and has no `#`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Tag {
    pub name: String,
    pub start: usize,
    pub end: usize,
    pub line: usize,
}

/// Parses a wiki-link that starts at the beginning of `s`.
/// Returns the total token length (including brackets) and the parts.
/// Rejects empty titles, newlines, and nested brackets.
pub fn parse_wikilink_at(s: &str) -> Option<(usize, ParsedWikiLink)> {
    let rest = s.strip_prefix("[[")?;
    let close = rest.find("]]")?;
    let inner = &rest[..close];
    if inner.chars().any(|c| matches!(c, '\n' | '\r' | '[' | ']')) {
        return None;
    }
    let (left, alias_raw) = match inner.find('|') {
        Some(p) => (&inner[..p], Some(&inner[p + 1..])),
        None => (inner, None),
    };
    let (title_part, anchor_raw) = match left.find('#') {
        Some(p) => (&left[..p], Some(&left[p + 1..])),
        None => (left, None),
    };
    let title = title_part.trim();
    if title.is_empty() {
        return None;
    }
    let lead = title_part.len() - title_part.trim_start().len();
    let title_start = 2 + lead;
    let anchor = anchor_raw
        .map(str::trim)
        .filter(|a| !a.is_empty())
        .map(str::to_string);
    let alias = alias_raw
        .map(str::trim)
        .filter(|a| !a.is_empty())
        .map(str::to_string);
    Some((
        close + 4,
        ParsedWikiLink {
            target: title.to_string(),
            anchor,
            alias,
            title_range: title_start..title_start + title.len(),
        },
    ))
}

/// Extracts every wiki-link outside code, in document order.
pub fn extract_wikilinks(src: &str) -> Vec<WikiLink> {
    let masked = mask_code(src);
    let mut out = Vec::new();
    let mut lines = LineCounter::default();
    let mut i = 0;
    while let Some(off) = masked[i..].find("[[") {
        let start = i + off;
        let Some((len, _)) = parse_wikilink_at(&masked[start..]) else {
            i = start + 1;
            continue;
        };
        let end = start + len;
        // A link that overlaps a code span is not a link.
        if src[start..end] != masked[start..end] {
            i = start + 1;
            continue;
        }
        let Some((_, p)) = parse_wikilink_at(&src[start..end]) else {
            i = start + 1;
            continue;
        };
        out.push(WikiLink {
            target: p.target,
            anchor: p.anchor,
            alias: p.alias,
            start,
            end,
            title_start: start + p.title_range.start,
            title_end: start + p.title_range.end,
            line: lines.line_at(src, start),
        });
        i = end;
    }
    out
}

/// Extracts `#tag` occurrences outside code. A tag starts at a `#` that is at
/// the start of the text or follows whitespace, and it must contain at least
/// one non-digit (so `#1` is not a tag and `# Heading` is not a tag).
pub fn extract_tags(src: &str) -> Vec<Tag> {
    let masked = mask_code(src);
    let chars: Vec<(usize, char)> = masked.char_indices().collect();
    let mut out = Vec::new();
    let mut lines = LineCounter::default();
    let mut k = 0;
    while k < chars.len() {
        let (pos, ch) = chars[k];
        let at_boundary = k == 0 || chars[k - 1].1.is_whitespace();
        if ch == '#' && at_boundary {
            let mut j = k + 1;
            while j < chars.len() && is_tag_char(chars[j].1) {
                j += 1;
            }
            if j > k + 1 {
                let end = if j < chars.len() { chars[j].0 } else { masked.len() };
                let name = &src[pos + 1..end];
                if name.chars().any(|c| !c.is_ascii_digit()) {
                    out.push(Tag {
                        name: name.to_lowercase(),
                        start: pos,
                        end,
                        line: lines.line_at(src, pos),
                    });
                }
                k = j;
                continue;
            }
        }
        k += 1;
    }
    out
}

fn is_tag_char(c: char) -> bool {
    c.is_alphanumeric() || matches!(c, '_' | '-' | '/')
}

/// Normalizes a note title or path for case-insensitive matching:
/// trims, turns `\` into `/`, drops a trailing `.md`, collapses whitespace,
/// and lowercases.
pub fn normalize_title(s: &str) -> String {
    let mut t: String = s.trim().replace('\\', "/");
    if t.to_ascii_lowercase().ends_with(".md") {
        t.truncate(t.len() - 3);
    }
    t.split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase()
}

/// Incremental byte-offset to line-number mapping. Offsets must be non-decreasing.
#[derive(Default)]
struct LineCounter {
    pos: usize,
    line: usize,
}

impl LineCounter {
    fn line_at(&mut self, src: &str, at: usize) -> usize {
        self.line += src[self.pos..at].bytes().filter(|&b| b == b'\n').count();
        self.pos = at;
        self.line + 1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_plain_alias_anchor_and_spacing() {
        let (len, p) = parse_wikilink_at("[[ Alpha |first]] tail").unwrap();
        assert_eq!(len, "[[ Alpha |first]]".len());
        assert_eq!(p.target, "Alpha");
        assert_eq!(p.alias.as_deref(), Some("first"));
        assert_eq!(&"[[ Alpha |first]]"[p.title_range.clone()], "Alpha");

        let (_, q) = parse_wikilink_at("[[Note#Intro|x]]").unwrap();
        assert_eq!(q.target, "Note");
        assert_eq!(q.anchor.as_deref(), Some("Intro"));
    }

    #[test]
    fn rejects_empty_and_malformed() {
        assert!(parse_wikilink_at("[[]]").is_none());
        assert!(parse_wikilink_at("[[|alias]]").is_none());
        assert!(parse_wikilink_at("[[a[b]]").is_none());
        assert!(parse_wikilink_at("[[unclosed").is_none());
    }

    #[test]
    fn extracts_links_and_ignores_code() {
        let src = "Go to [[Home|start]] and `[[Nope]]`.\n```\n[[Hidden]]\n```\n[[Second]]";
        let links = extract_wikilinks(src);
        let targets: Vec<&str> = links.iter().map(|l| l.target.as_str()).collect();
        assert_eq!(targets, vec!["Home", "Second"]);
        assert_eq!(links[0].alias.as_deref(), Some("start"));
        assert_eq!(links[0].line, 1);
        assert_eq!(links[1].line, 5);
        assert_eq!(&src[links[1].start..links[1].end], "[[Second]]");
        assert_eq!(&src[links[0].title_start..links[0].title_end], "Home");
    }

    #[test]
    fn link_overlapping_code_span_is_skipped() {
        assert!(extract_wikilinks("[[a `]]` b").is_empty());
    }

    #[test]
    fn extracts_tags_with_boundaries_and_code_masking() {
        let src = "# Title\n#alpha and text #Beta/Sub-1 `#code` x#no\n#2024 #42a";
        let tags = extract_tags(src);
        let names: Vec<&str> = tags.iter().map(|t| t.name.as_str()).collect();
        assert_eq!(names, vec!["alpha", "beta/sub-1", "42a"]);
        assert_eq!(tags[0].line, 2);
        assert_eq!(tags[2].line, 3);
    }

    #[test]
    fn tags_inside_fences_are_ignored() {
        assert!(extract_tags("```\n#nope\n```\n").is_empty());
    }

    #[test]
    fn normalizes_titles_and_paths() {
        assert_eq!(normalize_title("  Daily   Notes.MD "), "daily notes");
        assert_eq!(normalize_title("Folder\\Sub/Note.md"), "folder/sub/note");
    }
}
