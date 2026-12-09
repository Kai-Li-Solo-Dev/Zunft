//! Safe rename refactoring of wiki-link targets.
//!
//! Only the note part of matching `[[target]]`, `[[target|alias]]` and
//! `[[target#heading]]` links is rewritten; aliases, headings, surrounding
//! whitespace and everything inside code blocks / inline code stay untouched.

use crate::ast::{Inline, Span};
use crate::block::parse_document;
use crate::extract::visit_blocks;
use crate::normalize::normalize_key;
use std::fmt;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RenameOutcome {
    pub text: String,
    pub replacements: usize,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RenameError {
    EmptyTitle,
    InvalidCharacter(char),
}

impl fmt::Display for RenameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            RenameError::EmptyTitle => write!(f, "title must not be empty"),
            RenameError::InvalidCharacter(c) => write!(f, "title must not contain {c:?}"),
        }
    }
}

impl std::error::Error for RenameError {}

/// Characters that would break wiki-link syntax if put into a target.
pub const FORBIDDEN_TITLE_CHARS: &[char] = &['[', ']', '|', '#', '^', '\n', '\r'];

pub fn validate_title(title: &str) -> Result<(), RenameError> {
    if title.trim().is_empty() {
        return Err(RenameError::EmptyTitle);
    }
    if let Some(c) = title.chars().find(|c| FORBIDDEN_TITLE_CHARS.contains(c)) {
        return Err(RenameError::InvalidCharacter(c));
    }
    Ok(())
}

/// Rewrite every wiki-link whose target matches `old_title` (case-insensitive,
/// normalised) so it points at `new_title`.
pub fn rename_wikilinks(src: &str, old_title: &str, new_title: &str) -> Result<RenameOutcome, RenameError> {
    rename_wikilinks_many(src, &[(old_title.to_string(), new_title.to_string())])
}

/// Like [`rename_wikilinks`] with several `(old, new)` pairs applied in a
/// single pass (the first matching pair wins for each link).
pub fn rename_wikilinks_many(src: &str, pairs: &[(String, String)]) -> Result<RenameOutcome, RenameError> {
    let mut keyed = Vec::with_capacity(pairs.len());
    for (old, new) in pairs {
        if old.trim().is_empty() {
            return Err(RenameError::EmptyTitle);
        }
        validate_title(new)?;
        keyed.push((normalize_key(old), new.trim().to_string()));
    }

    let doc = parse_document(src);
    let mut edits: Vec<(Span, String)> = Vec::new();
    visit_blocks(&doc.blocks, &mut |node| {
        if let Inline::WikiLink(w) = node {
            if w.target.is_empty() {
                return;
            }
            let key = normalize_key(&w.target);
            if let Some((_, new)) = keyed.iter().find(|(old_key, _)| *old_key == key) {
                let original = &src[w.target_span.start..w.target_span.end];
                let keeps_ext = original.to_lowercase().ends_with(".md") && !new.to_lowercase().ends_with(".md");
                let replacement = if keeps_ext { format!("{new}.md") } else { new.clone() };
                if replacement != original {
                    edits.push((w.target_span, replacement));
                }
            }
        }
    });

    edits.sort_by_key(|(span, _)| span.start);
    let mut text = String::with_capacity(src.len());
    let mut last = 0;
    for (span, rep) in &edits {
        text.push_str(&src[last..span.start]);
        text.push_str(rep);
        last = span.end;
    }
    text.push_str(&src[last..]);
    Ok(RenameOutcome { text, replacements: edits.len() })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ren(src: &str, old: &str, new: &str) -> (String, usize) {
        let o = rename_wikilinks(src, old, new).unwrap();
        (o.text, o.replacements)
    }

    #[test]
    fn rewrites_plain_and_aliased_links_preserving_alias() {
        let (t, n) = ren("a [[Old]] b [[old|Alias]] c [[ OLD  #Sec | x ]] d [[Older]]", "Old", "New Name");
        assert_eq!(t, "a [[New Name]] b [[New Name|Alias]] c [[ New Name  #Sec | x ]] d [[Older]]");
        assert_eq!(n, 3);
    }

    #[test]
    fn leaves_code_untouched() {
        let src = "[[Old]]\n\n```\n[[Old]]\n```\n\n`[[Old]]` and [[Old|o]]\n";
        let (t, n) = ren(src, "old", "New");
        assert_eq!(t, "[[New]]\n\n```\n[[Old]]\n```\n\n`[[Old]]` and [[New|o]]\n");
        assert_eq!(n, 2);
    }

    #[test]
    fn keeps_md_extension_and_crlf() {
        let (t, _) = ren("x [[Old.md]]\r\ny [[Old]]\r\n", "Old", "New");
        assert_eq!(t, "x [[New.md]]\r\ny [[New]]\r\n");
    }

    #[test]
    fn rejects_invalid_titles() {
        assert_eq!(rename_wikilinks("x", "a", "b|c"), Err(RenameError::InvalidCharacter('|')));
        assert_eq!(rename_wikilinks("x", "a", "  "), Err(RenameError::EmptyTitle));
        assert_eq!(rename_wikilinks("x", "", "b"), Err(RenameError::EmptyTitle));
    }

    #[test]
    fn untouched_text_is_byte_identical() {
        let src = "# H\n\n* list [[other]]\n\n> quote [[old]]";
        let (t, n) = ren(src, "old", "new");
        assert_eq!(n, 1);
        assert_eq!(t, "# H\n\n* list [[other]]\n\n> quote [[new]]");
    }

    #[test]
    fn multiple_pairs_in_one_pass() {
        let o = rename_wikilinks_many(
            "[[Alpha]] [[Projects/Alpha|p]]",
            &[("Alpha".into(), "Beta".into()), ("projects/alpha".into(), "Projects/Beta".into())],
        )
        .unwrap();
        assert_eq!(o.text, "[[Beta]] [[Projects/Beta|p]]");
    }
}
