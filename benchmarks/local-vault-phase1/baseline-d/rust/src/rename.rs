//! Safe wiki-link rename: rewrites `[[old]]`, `[[old|alias]]` and
//! `[[old#anchor|alias]]` to the new title inside one note body.
//!
//! Only the title span changes. Aliases, anchors and spacing are kept, and
//! code spans and fenced blocks are never touched (they are never extracted).

use std::fmt;

use crate::links::{extract_wikilinks, normalize_title};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RenameError {
    EmptyTitle,
    ForbiddenChar(char),
}

impl fmt::Display for RenameError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            RenameError::EmptyTitle => write!(f, "new title is empty"),
            RenameError::ForbiddenChar(c) => write!(f, "new title contains forbidden character {:?}", c),
        }
    }
}

impl std::error::Error for RenameError {}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RenameOutcome {
    pub body: String,
    pub replacements: usize,
}

/// Checks that `title` can be a note title (it becomes a file name).
/// Returns the trimmed title.
pub fn validate_title(title: &str) -> Result<&str, RenameError> {
    let t = title.trim();
    if t.is_empty() {
        return Err(RenameError::EmptyTitle);
    }
    if let Some(c) = t
        .chars()
        .find(|c| matches!(c, '[' | ']' | '|' | '#' | '/' | '\\' | '\n' | '\r'))
    {
        return Err(RenameError::ForbiddenChar(c));
    }
    Ok(t)
}

/// Rewrites every wiki-link whose title normalizes to the same key as `old_title`.
/// Matching is case-insensitive and ignores a trailing `.md`.
pub fn rename_wikilinks(
    body: &str,
    old_title: &str,
    new_title: &str,
) -> Result<RenameOutcome, RenameError> {
    let new = validate_title(new_title)?;
    let old_key = normalize_title(old_title);

    let spans: Vec<(usize, usize)> = extract_wikilinks(body)
        .into_iter()
        .filter(|l| normalize_title(&l.target) == old_key)
        .map(|l| (l.title_start, l.title_end))
        .collect();

    let mut out = body.to_string();
    for &(start, end) in spans.iter().rev() {
        out.replace_range(start..end, new);
    }
    Ok(RenameOutcome {
        body: out,
        replacements: spans.len(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rewrites_plain_alias_and_anchor_forms() {
        let body = "A [[Old]] B [[old|shown]] C [[OLD#part|x]] D [[Other]]";
        let r = rename_wikilinks(body, "old", "New Name").unwrap();
        assert_eq!(
            r.body,
            "A [[New Name]] B [[New Name|shown]] C [[New Name#part|x]] D [[Other]]"
        );
        assert_eq!(r.replacements, 3);
    }

    #[test]
    fn leaves_code_spans_and_fences_alone() {
        let body = "`[[Old]]` and\n```\n[[Old]]\n```\nreal [[Old]]";
        let r = rename_wikilinks(body, "Old", "Fresh").unwrap();
        assert_eq!(r.body, "`[[Old]]` and\n```\n[[Old]]\n```\nreal [[Fresh]]");
        assert_eq!(r.replacements, 1);
    }

    #[test]
    fn keeps_md_suffix_matching_and_spacing() {
        let r = rename_wikilinks("[[  old.md  |a]]", "Old", "N").unwrap();
        assert_eq!(r.body, "[[  N  |a]]");
    }

    #[test]
    fn no_match_returns_body_unchanged() {
        let r = rename_wikilinks("[[Other]]", "Old", "New").unwrap();
        assert_eq!(r.body, "[[Other]]");
        assert_eq!(r.replacements, 0);
    }

    #[test]
    fn rejects_invalid_new_titles() {
        assert_eq!(rename_wikilinks("x", "a", "  "), Err(RenameError::EmptyTitle));
        assert_eq!(
            rename_wikilinks("x", "a", "b|c"),
            Err(RenameError::ForbiddenChar('|'))
        );
        assert_eq!(
            rename_wikilinks("x", "a", "dir/b"),
            Err(RenameError::ForbiddenChar('/'))
        );
    }
}
