//! Safe wiki-link rename: rewrites `[[old]]`, `[[old|alias]]` and `[[old#anchor|alias]]`
//! references. Fenced code blocks and inline code spans are left untouched.

use std::fmt;

use crate::inline::{segments, Segment};
use crate::links::normalize_key;
use crate::markdown::{is_fence_close, is_fence_open};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RenameOutcome {
    pub body: String,
    pub replaced: usize,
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
            RenameError::InvalidCharacter(c) => {
                write!(f, "title must not contain {:?}", c)
            }
        }
    }
}

impl std::error::Error for RenameError {}

/// Rewrite every wiki-link whose target matches `old_title` (normalized, case-insensitive)
/// so it points at `new_title`. Anchors and aliases are preserved. Line endings are kept.
pub fn rename_wikilinks(body: &str, old_title: &str, new_title: &str) -> Result<RenameOutcome, RenameError> {
    let new_title = new_title.trim();
    if new_title.is_empty() {
        return Err(RenameError::EmptyTitle);
    }
    if let Some(c) = new_title.chars().find(|c| matches!(c, '[' | ']' | '|' | '#' | '\n' | '\r')) {
        return Err(RenameError::InvalidCharacter(c));
    }
    let old_key = normalize_key(old_title);
    if old_key.is_empty() {
        return Err(RenameError::EmptyTitle);
    }

    let mut out = String::with_capacity(body.len());
    let mut replaced = 0usize;
    let mut in_fence = false;
    for piece in body.split_inclusive('\n') {
        let line = piece.trim_end_matches(|c| c == '\n' || c == '\r');
        let ending = &piece[line.len()..];
        if in_fence {
            if is_fence_close(line) {
                in_fence = false;
            }
            out.push_str(piece);
            continue;
        }
        if is_fence_open(line) {
            in_fence = true;
            out.push_str(piece);
            continue;
        }
        let mut last = 0usize;
        for seg in segments(line) {
            if let Segment::Wiki(w) = seg {
                if normalize_key(w.target) != old_key {
                    continue;
                }
                out.push_str(&line[last..w.start]);
                out.push_str("[[");
                out.push_str(new_title);
                if let Some(anchor) = w.anchor {
                    out.push('#');
                    out.push_str(anchor);
                }
                if let Some(alias) = w.alias {
                    out.push('|');
                    out.push_str(alias);
                }
                out.push_str("]]");
                last = w.end;
                replaced += 1;
            }
        }
        out.push_str(&line[last..]);
        out.push_str(ending);
    }
    Ok(RenameOutcome { body: out, replaced })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserves_alias_and_anchor() {
        let r = rename_wikilinks("See [[Old Name|alias]] and [[old name#Sec]] and [[Other]]", "Old Name", "New Title")
            .unwrap();
        assert_eq!(r.body, "See [[New Title|alias]] and [[New Title#Sec]] and [[Other]]");
        assert_eq!(r.replaced, 2);
    }

    #[test]
    fn leaves_code_untouched() {
        let body = "`[[Old]]`\n```\n[[Old]]\n```\n[[Old]]";
        let r = rename_wikilinks(body, "Old", "New").unwrap();
        assert_eq!(r.body, "`[[Old]]`\n```\n[[Old]]\n```\n[[New]]");
        assert_eq!(r.replaced, 1);
    }

    #[test]
    fn keeps_line_endings() {
        let r = rename_wikilinks("[[Old]]\r\nx\n[[OLD|a]]", "old", "New").unwrap();
        assert_eq!(r.body, "[[New]]\r\nx\n[[New|a]]");
        assert_eq!(r.replaced, 2);
    }

    #[test]
    fn rejects_bad_titles() {
        assert_eq!(rename_wikilinks("x", "Old", "a|b"), Err(RenameError::InvalidCharacter('|')));
        assert_eq!(rename_wikilinks("x", "Old", "  "), Err(RenameError::EmptyTitle));
    }
}
