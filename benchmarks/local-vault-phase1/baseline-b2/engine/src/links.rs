//! Wiki-link and tag extraction (pure functions, no I/O).

use crate::scan::{walk, Event};

/// A wiki-link occurrence extracted from a note body.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiLink {
    /// Target exactly as written (trimmed, without `#fragment`).
    pub target: String,
    /// Normalized target used for case-insensitive matching.
    pub normalized: String,
    /// Optional `#heading` fragment.
    pub fragment: Option<String>,
    /// Alias text from `[[target|alias]]`, if any.
    pub display: Option<String>,
    /// 1-based source line.
    pub line: usize,
}

impl WikiLink {
    /// Text shown to the reader: the alias, else the target as written.
    pub fn display_text(&self) -> &str {
        self.display.as_deref().unwrap_or(&self.target)
    }
}

/// Normalizes a note title or path for matching: trims, converts `\` to `/`,
/// drops a trailing `.md`, collapses whitespace and lowercases.
pub fn normalize_title(s: &str) -> String {
    let s = s.trim().replace('\\', "/");
    let s = if s.len() >= 3 && s[s.len() - 3..].eq_ignore_ascii_case(".md") {
        &s[..s.len() - 3]
    } else {
        &s[..]
    };
    let segments: Vec<String> = s
        .split('/')
        .map(|seg| seg.split_whitespace().collect::<Vec<_>>().join(" "))
        .filter(|seg| !seg.is_empty())
        .collect();
    segments.join("/").to_lowercase()
}

/// Extracts all wiki-links (in source order), ignoring code blocks and code spans.
pub fn extract_wikilinks(src: &str) -> Vec<WikiLink> {
    let mut out = Vec::new();
    walk(src, |e| {
        if let Event::WikiLink { line, link, .. } = e {
            out.push(WikiLink {
                normalized: normalize_title(&link.target),
                target: link.target,
                fragment: link.fragment,
                display: link.display,
                line,
            });
        }
    });
    out
}

/// Extracts the distinct tags of a note (lowercased, without `#`, sorted).
pub fn extract_tags(src: &str) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    walk(src, |e| {
        if let Event::Tag { name, .. } = e {
            out.push(name.to_lowercase());
        }
    });
    out.sort();
    out.dedup();
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalizes() {
        assert_eq!(normalize_title("  My   Note.MD "), "my note");
        assert_eq!(normalize_title("Folder\\Sub / Note"), "folder/sub/note");
    }

    #[test]
    fn extracts_links_outside_code() {
        let src = "See [[Alpha]] and [[beta|B]].\n`[[NotMe]]`\n```\n[[Nope]] #nope\n```\n[[Gamma#Intro]]\n";
        let links = extract_wikilinks(src);
        let t: Vec<_> = links.iter().map(|l| l.target.as_str()).collect();
        assert_eq!(t, vec!["Alpha", "beta", "Gamma"]);
        assert_eq!(links[1].display.as_deref(), Some("B"));
        assert_eq!(links[1].display_text(), "B");
        assert_eq!(links[2].fragment.as_deref(), Some("Intro"));
        assert_eq!(links[2].line, 6);
    }

    #[test]
    fn extracts_tags_outside_code() {
        let src = "#Rust and #ideas, not a#tag\n`#code` \\#escaped\n~~~\n#fenced\n~~~\n- #ideas again #2024 #y2024\n";
        assert_eq!(extract_tags(src), vec!["ideas", "rust", "y2024"]);
    }

    #[test]
    fn heading_is_not_tag() {
        assert!(extract_tags("# Title\n## Sub\n").is_empty());
    }
}
