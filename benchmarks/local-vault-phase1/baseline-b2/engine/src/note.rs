//! Note-level parsing: combines rendering and extraction into one pure value
//! that is serialized to JSON for the TypeScript layer.

use crate::json;
use crate::links::{extract_tags, extract_wikilinks, normalize_title, WikiLink};
use crate::markdown::render_html;
use crate::rename::RenameChange;

/// A fully parsed note.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ParsedNote {
    /// Vault-relative path with `/` separators, e.g. `projects/Alpha.md`.
    pub path: String,
    /// Title derived from the file name (without `.md`).
    pub title: String,
    pub body: String,
    pub html: String,
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}

/// Title of a note given its vault-relative path.
pub fn title_from_path(path: &str) -> String {
    let path = path.replace('\\', "/");
    let name = path.rsplit('/').next().unwrap_or("");
    let name = if name.len() >= 3 && name[name.len() - 3..].eq_ignore_ascii_case(".md") {
        &name[..name.len() - 3]
    } else {
        name
    };
    name.to_string()
}

/// Parses one note (pure: the caller supplies path and content).
pub fn parse_note(path: &str, body: &str) -> ParsedNote {
    ParsedNote {
        path: path.replace('\\', "/"),
        title: title_from_path(path),
        body: body.to_string(),
        html: render_html(body),
        links: extract_wikilinks(body),
        tags: extract_tags(body),
    }
}

fn link_json(l: &WikiLink) -> String {
    json::object(&[
        ("target", json::string(&l.target)),
        ("normalized", json::string(&l.normalized)),
        ("fragment", json::opt_string(l.fragment.as_deref())),
        ("display", json::opt_string(l.display.as_deref())),
        ("line", l.line.to_string()),
    ])
}

impl ParsedNote {
    pub fn to_json(&self) -> String {
        json::object(&[
            ("path", json::string(&self.path)),
            ("title", json::string(&self.title)),
            ("normalizedPath", json::string(&normalize_title(&self.path))),
            ("normalizedTitle", json::string(&normalize_title(&self.title))),
            ("body", json::string(&self.body)),
            ("html", json::string(&self.html)),
            ("links", json::array(self.links.iter().map(link_json))),
            ("tags", json::array(self.tags.iter().map(|t| json::string(t)))),
        ])
    }
}

/// Serializes a parsed vault: `{"notes":[...]}`.
pub fn vault_to_json(notes: &[ParsedNote]) -> String {
    json::object(&[("notes", json::array(notes.iter().map(ParsedNote::to_json)))])
}

/// Serializes a rename result: `{"old":..,"new":..,"changes":[{path,body,replacements}]}`.
pub fn rename_to_json(old_title: &str, new_title: &str, changes: &[RenameChange]) -> String {
    json::object(&[
        ("old", json::string(old_title)),
        ("new", json::string(new_title)),
        (
            "changes",
            json::array(changes.iter().map(|c| {
                json::object(&[
                    ("path", json::string(&c.path)),
                    ("body", json::string(&c.body)),
                    ("replacements", c.replacements.to_string()),
                ])
            })),
        ),
    ])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_note() {
        let n = parse_note("dir\\My Note.md", "# T\n[[A|b]] #x\n");
        assert_eq!(n.path, "dir/My Note.md");
        assert_eq!(n.title, "My Note");
        assert_eq!(n.links.len(), 1);
        assert_eq!(n.tags, vec!["x"]);
        let j = n.to_json();
        assert!(j.contains("\"normalizedPath\":\"dir/my note\""));
        assert!(j.contains("\"display\":\"b\""));
    }
}
