//! Key normalisation used for case-insensitive wiki-link matching.
//!
//! The TypeScript side (`ts/src/normalize.ts`) implements the exact same rules.

/// Normalise a note title, a note path or a wiki-link target to a lookup key:
/// - trim, convert `\` to `/`, drop leading `./` and `/`
/// - drop a trailing `.md` extension (case-insensitive)
/// - trim every path segment and collapse inner whitespace runs to one space
/// - lowercase (Unicode aware)
pub fn normalize_key(input: &str) -> String {
    let mut s = input.trim().replace('\\', "/");
    loop {
        if let Some(rest) = s.strip_prefix("./") {
            s = rest.to_string();
        } else if let Some(rest) = s.strip_prefix('/') {
            s = rest.to_string();
        } else {
            break;
        }
    }
    if s.len() >= 3 && s.is_char_boundary(s.len() - 3) && s[s.len() - 3..].eq_ignore_ascii_case(".md") {
        s.truncate(s.len() - 3);
    }
    let segments: Vec<String> = s
        .split('/')
        .map(|seg| seg.split_whitespace().collect::<Vec<_>>().join(" "))
        .collect();
    segments.join("/").to_lowercase()
}

/// Title of a note derived from its vault-relative path: the file stem.
pub fn title_from_path(path: &str) -> String {
    let p = path.replace('\\', "/");
    let file = p.rsplit('/').next().unwrap_or("");
    if file.len() >= 3 && file.is_char_boundary(file.len() - 3) && file[file.len() - 3..].eq_ignore_ascii_case(".md") {
        file[..file.len() - 3].to_string()
    } else {
        file.to_string()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalizes_case_whitespace_and_extension() {
        assert_eq!(normalize_key("  My   Note.MD "), "my note");
        assert_eq!(normalize_key("./Folder / Sub Note"), "folder/sub note");
        assert_eq!(normalize_key("a\\b.md"), "a/b");
        assert_eq!(normalize_key("Ünïcode Ä"), "ünïcode ä");
    }

    #[test]
    fn title_is_file_stem() {
        assert_eq!(title_from_path("Projects/Alpha Plan.md"), "Alpha Plan");
        assert_eq!(title_from_path("Root.md"), "Root");
    }
}
