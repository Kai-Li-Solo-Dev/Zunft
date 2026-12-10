//! Wiki-link value type and the key normalization used for title/path matching.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiLink {
    /// Target as written (without `#anchor` and without `|alias`), trimmed.
    pub target: String,
    /// Text shown for the link (alias if given, otherwise the target).
    pub display: String,
}

/// Normalize a note title or path for case-insensitive matching:
/// trim, `\` -> `/`, strip a trailing `.md`, strip surrounding `/`,
/// collapse whitespace and lowercase.
pub fn normalize_key(s: &str) -> String {
    let mut t = s.trim().replace('\\', "/");
    if t.to_ascii_lowercase().ends_with(".md") {
        let n = t.len() - 3;
        t.truncate(n);
    }
    let t = t.trim_matches('/');
    t.split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalizes_titles_and_paths() {
        assert_eq!(normalize_key("  Folder\\Note.MD "), "folder/note");
        assert_eq!(normalize_key("/Project   Alpha/"), "project alpha");
        assert_eq!(normalize_key("Beta"), "beta");
    }
}
