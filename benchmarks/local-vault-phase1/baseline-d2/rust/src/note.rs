//! In-memory note record built from a path and a body. No disk access.

use crate::links::{normalize_key, WikiLink};
use crate::markdown::parse_note;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NoteRecord {
    /// Vault-relative path with `/` separators, e.g. `projects/Beta.md`.
    pub path: String,
    /// File name without the `.md` extension.
    pub title: String,
    /// `normalize_key(title)`, used for wiki-link matching.
    pub key: String,
    pub body: String,
    pub html: String,
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}

pub fn build_note(path: &str, body: &str) -> NoteRecord {
    let title = title_from_path(path);
    let parsed = parse_note(body);
    NoteRecord {
        path: path.to_string(),
        key: normalize_key(&title),
        title,
        body: body.to_string(),
        html: parsed.html,
        links: parsed.links,
        tags: parsed.tags,
    }
}

/// `projects/Beta.md` -> `Beta`.
pub fn title_from_path(path: &str) -> String {
    let file = path.rsplit('/').next().unwrap_or(path);
    if file.to_ascii_lowercase().ends_with(".md") {
        file[..file.len() - 3].to_string()
    } else {
        file.to_string()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_record_from_path() {
        let n = build_note("projects/Beta.md", "Links [[Alpha]] #Tag");
        assert_eq!(n.title, "Beta");
        assert_eq!(n.key, "beta");
        assert_eq!(n.links.len(), 1);
        assert_eq!(n.tags, vec!["tag"]);
    }
}
