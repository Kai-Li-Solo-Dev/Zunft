//! Wiki-link and tag extraction. Works on the parsed document, so anything
//! inside fenced code blocks or inline code spans is never reported.

use crate::ast::{Block, Inline, Span};
use crate::block::{parse_document, Document};
use crate::normalize::normalize_key;

#[derive(Debug, Clone, PartialEq)]
pub struct ExtractedLink {
    /// Note part of the target as written (e.g. `Projects/Alpha`).
    pub target: String,
    /// Normalised lookup key of `target` (e.g. `projects/alpha`).
    pub key: String,
    pub heading: Option<String>,
    pub display: Option<String>,
    /// 1-based source line of the link.
    pub line: usize,
    pub span: Span,
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct Extracted {
    /// Every wiki-link occurrence in document order (duplicates kept).
    pub links: Vec<ExtractedLink>,
    /// Lowercased, de-duplicated, sorted tag names (without `#`).
    pub tags: Vec<String>,
}

/// Extract wiki-links and tags from Markdown source.
pub fn extract(src: &str) -> Extracted {
    extract_from_document(src, &parse_document(src))
}

/// Same as [`extract`] but reuses an already-parsed document of `src`.
pub fn extract_from_document(src: &str, doc: &Document) -> Extracted {
    let mut links = Vec::new();
    let mut tags = Vec::new();
    visit_blocks(&doc.blocks, &mut |node| match node {
        Inline::WikiLink(w) if !w.target.is_empty() => links.push(ExtractedLink {
            target: w.target.clone(),
            key: normalize_key(&w.target),
            heading: w.heading.clone(),
            display: w.display.clone(),
            line: line_of(src, w.span.start),
            span: w.span,
        }),
        Inline::Tag(t) => tags.push(t.name.to_lowercase()),
        _ => {}
    });
    tags.sort();
    tags.dedup();
    Extracted { links, tags }
}

pub fn extract_wikilinks(src: &str) -> Vec<ExtractedLink> {
    extract(src).links
}

pub fn extract_tags(src: &str) -> Vec<String> {
    extract(src).tags
}

fn line_of(src: &str, offset: usize) -> usize {
    src.as_bytes()[..offset.min(src.len())].iter().filter(|&&b| b == b'\n').count() + 1
}

/// Visit every inline node (depth-first, document order).
pub(crate) fn visit_blocks(blocks: &[Block], f: &mut dyn FnMut(&Inline)) {
    for b in blocks {
        match b {
            Block::Heading { content, .. } | Block::Paragraph(content) => visit_inlines(content, f),
            Block::List { items, .. } => {
                for item in items {
                    visit_blocks(item, f);
                }
            }
            Block::CodeBlock { .. } | Block::ThematicBreak => {}
        }
    }
}

fn visit_inlines(nodes: &[Inline], f: &mut dyn FnMut(&Inline)) {
    for n in nodes {
        f(n);
        match n {
            Inline::Strong(c) | Inline::Emph(c) => visit_inlines(c, f),
            Inline::Link { children, .. } => visit_inlines(children, f),
            _ => {}
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn extracts_links_with_alias_and_heading() {
        let e = extract("# T\nGo to [[Alpha]] or [[beta note|Beta]] and [[Gamma#Intro|g]].\n");
        let got: Vec<_> = e.links.iter().map(|l| (l.target.as_str(), l.key.as_str(), l.display.as_deref(), l.line)).collect();
        assert_eq!(
            got,
            vec![("Alpha", "alpha", None, 2), ("beta note", "beta note", Some("Beta"), 2), ("Gamma", "gamma", Some("g"), 2)]
        );
        assert_eq!(e.links[2].heading.as_deref(), Some("Intro"));
    }

    #[test]
    fn ignores_code_blocks_and_inline_code() {
        let src = "Real [[A]] #real\n\n```\n[[B]] #fenced\n```\n\n~~~\n[[C]]\n~~~\n\nInline `[[D]] #inline` and ``x [[E]] ` y``\n    \n- item [[F]] `#nope`\n";
        let e = extract(src);
        let keys: Vec<_> = e.links.iter().map(|l| l.key.as_str()).collect();
        assert_eq!(keys, vec!["a", "f"]);
        assert_eq!(e.tags, vec!["real"]);
    }

    #[test]
    fn tags_are_lowercased_deduped_and_sorted() {
        let e = extract("#Zed #alpha\n## Heading #Alpha\n- #nested/tag");
        assert_eq!(e.tags, vec!["alpha", "nested/tag", "zed"]);
    }

    #[test]
    fn links_inside_emphasis_lists_and_headings_are_found() {
        let e = extract("## About [[H]]\n\n**see [[S]]**\n\n1. [[L]]\n   - deep [[N]]\n");
        let keys: Vec<_> = e.links.iter().map(|l| l.key.as_str()).collect();
        assert_eq!(keys, vec!["h", "s", "l", "n"]);
    }

    #[test]
    fn same_note_heading_links_and_invalid_forms_are_skipped() {
        let e = extract("[[#Local]] [[]] [[ | x]] [[a\nb]] \\[[esc]]");
        assert!(e.links.is_empty(), "{:?}", e.links);
    }

    #[test]
    fn urls_and_headings_are_not_tags() {
        let e = extract("# Title\nhttps://x.com/#frag and issue #42 and C# and #ok");
        assert_eq!(e.tags, vec!["ok"]);
    }
}
