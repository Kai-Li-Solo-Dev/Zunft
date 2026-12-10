//! Safe rename refactoring: rewrites `[[old]]`, `[[old|alias]]` and
//! `[[old#frag|alias]]` references to a new title, leaving fenced code,
//! inline code and everything else byte-for-byte untouched.

use crate::links::normalize_title;
use crate::scan::{walk, Event};

/// Errors for an invalid rename request.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RenameError {
    EmptyTitle,
    /// The new title contains a character that would break wiki-link syntax.
    InvalidChar(char),
}

impl std::fmt::Display for RenameError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            RenameError::EmptyTitle => write!(f, "title must not be empty"),
            RenameError::InvalidChar(c) => write!(f, "title must not contain {c:?}"),
        }
    }
}

impl std::error::Error for RenameError {}

/// Validates a title used as a wiki-link target.
pub fn validate_title(title: &str) -> Result<(), RenameError> {
    if title.trim().is_empty() {
        return Err(RenameError::EmptyTitle);
    }
    for c in title.chars() {
        if matches!(c, '[' | ']' | '|' | '#' | '`' | '\n' | '\r') {
            return Err(RenameError::InvalidChar(c));
        }
    }
    Ok(())
}

/// Rewrites references to `old_title` in one note body.
/// Returns the new body and the number of replaced links.
pub fn rename_links(src: &str, old_title: &str, new_title: &str) -> Result<(String, usize), RenameError> {
    validate_title(old_title)?;
    validate_title(new_title)?;
    let old_norm = normalize_title(old_title);
    let new_title = new_title.trim();
    let mut out = String::with_capacity(src.len());
    let mut last = 0;
    let mut count = 0;
    walk(src, |e| {
        if let Event::WikiLink { start, end, link, .. } = e {
            if normalize_title(&link.target) == old_norm {
                out.push_str(&src[last..start]);
                out.push_str("[[");
                out.push_str(new_title);
                if let Some(f) = &link.fragment {
                    out.push('#');
                    out.push_str(f);
                }
                if let Some(d) = &link.display {
                    out.push('|');
                    out.push_str(d);
                }
                out.push_str("]]");
                last = end;
                count += 1;
            }
        }
    });
    out.push_str(&src[last..]);
    Ok((out, count))
}

/// A note whose body changed because of a rename.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RenameChange {
    pub path: String,
    pub body: String,
    pub replacements: usize,
}

/// Applies [`rename_links`] across many `(path, body)` notes and returns only
/// the notes that changed (in input order).
pub fn rename_in_notes<'a, I>(notes: I, old_title: &str, new_title: &str) -> Result<Vec<RenameChange>, RenameError>
where
    I: IntoIterator<Item = (&'a str, &'a str)>,
{
    let mut out = Vec::new();
    for (path, body) in notes {
        let (new_body, n) = rename_links(body, old_title, new_title)?;
        if n > 0 {
            out.push(RenameChange { path: path.to_string(), body: new_body, replacements: n });
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rewrites_plain_alias_and_fragment() {
        let src = "[[Old Note]] [[old note|Alias]] [[OLD  NOTE#Sec|x]] [[Other]]";
        let (out, n) = rename_links(src, "Old Note", "New Note").unwrap();
        assert_eq!(out, "[[New Note]] [[New Note|Alias]] [[New Note#Sec|x]] [[Other]]");
        assert_eq!(n, 3);
    }

    #[test]
    fn leaves_code_untouched() {
        let src = "a [[Old]]\n`[[Old]]`\n```\n[[Old]]\n```\n\\[[Old]] tail\n";
        let (out, n) = rename_links(src, "old", "New").unwrap();
        assert_eq!(out, "a [[New]]\n`[[Old]]`\n```\n[[Old]]\n```\n\\[[Old]] tail\n");
        assert_eq!(n, 1);
    }

    #[test]
    fn preserves_crlf_and_unicode() {
        let src = "été [[Old]]\r\nfin\r\n";
        let (out, _) = rename_links(src, "Old", "Neu").unwrap();
        assert_eq!(out, "été [[Neu]]\r\nfin\r\n");
    }

    #[test]
    fn rejects_bad_titles() {
        assert_eq!(rename_links("x", "a", "b|c"), Err(RenameError::InvalidChar('|')));
        assert_eq!(rename_links("x", "a", "  "), Err(RenameError::EmptyTitle));
    }

    #[test]
    fn vault_rename_reports_only_changed() {
        let notes = [("a.md", "[[X]]"), ("b.md", "nothing"), ("c.md", "[[x|y]] [[x]]")];
        let ch = rename_in_notes(notes.iter().map(|(p, b)| (*p, *b)), "x", "Y").unwrap();
        assert_eq!(ch.len(), 2);
        assert_eq!(ch[1].body, "[[Y|y]] [[Y]]");
        assert_eq!(ch[1].replacements, 2);
    }
}
