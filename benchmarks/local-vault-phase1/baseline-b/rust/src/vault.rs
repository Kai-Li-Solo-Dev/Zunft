//! Vault-level, I/O-free operations: per-note analysis, the JSON contract
//! consumed by the TypeScript layer, and rename planning.
//!
//! Callers supply file contents; nothing here touches the filesystem.

use crate::block::parse_document;
use crate::extract::{extract_from_document, ExtractedLink};
use crate::json::Json;
use crate::normalize::{normalize_key, title_from_path};
use crate::render::render_blocks;
use crate::rename::{rename_wikilinks_many, validate_title};

/// JSON schema version of [`vault_to_json`] output.
pub const SCHEMA_VERSION: i64 = 1;

/// A Markdown file of the vault: vault-relative path (`/`-separated) + content.
#[derive(Debug, Clone, PartialEq)]
pub struct NoteInput {
    pub path: String,
    pub content: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct NoteRecord {
    pub path: String,
    pub title: String,
    pub key: String,
    pub title_key: String,
    pub body: String,
    pub html: String,
    pub links: Vec<ExtractedLink>,
    pub tags: Vec<String>,
}

/// Parse one note once and derive HTML, links and tags from the same AST.
pub fn analyze_note(path: &str, content: &str) -> NoteRecord {
    let doc = parse_document(content);
    let extracted = extract_from_document(content, &doc);
    let title = title_from_path(path);
    NoteRecord {
        path: path.to_string(),
        key: normalize_key(path),
        title_key: normalize_key(&title),
        title,
        body: content.to_string(),
        html: render_blocks(&doc.blocks),
        links: extracted.links,
        tags: extracted.tags,
    }
}

/// Analyse a whole vault; output is sorted by path for determinism.
pub fn analyze_vault(files: &[NoteInput]) -> Vec<NoteRecord> {
    let mut notes: Vec<NoteRecord> = files.iter().map(|f| analyze_note(&f.path, &f.content)).collect();
    notes.sort_by(|a, b| a.path.cmp(&b.path));
    notes
}

pub fn link_to_json(l: &ExtractedLink) -> Json {
    Json::obj(vec![
        ("target", Json::str(&l.target)),
        ("key", Json::str(&l.key)),
        ("heading", Json::opt_str(l.heading.as_deref())),
        ("display", Json::opt_str(l.display.as_deref())),
        ("line", Json::Int(l.line as i64)),
    ])
}

pub fn note_to_json(n: &NoteRecord) -> Json {
    Json::obj(vec![
        ("path", Json::str(&n.path)),
        ("title", Json::str(&n.title)),
        ("key", Json::str(&n.key)),
        ("titleKey", Json::str(&n.title_key)),
        ("body", Json::str(&n.body)),
        ("html", Json::str(&n.html)),
        ("links", Json::Arr(n.links.iter().map(link_to_json).collect())),
        ("tags", Json::Arr(n.tags.iter().map(Json::str).collect())),
    ])
}

/// The Rust -> TypeScript contract: `{ "version": 1, "notes": [NoteRecord...] }`.
pub fn vault_to_json(notes: &[NoteRecord]) -> Json {
    Json::obj(vec![
        ("version", Json::Int(SCHEMA_VERSION)),
        ("notes", Json::Arr(notes.iter().map(note_to_json).collect())),
    ])
}

/// What a vault-wide rename will do. Paths are vault-relative.
#[derive(Debug, Clone, PartialEq)]
pub struct RenamePlan {
    /// `(from, to)` if a note file matching the old title exists.
    pub file_move: Option<(String, String)>,
    /// `(original path, new content, replacement count)` for every changed note.
    pub edits: Vec<(String, String, usize)>,
}

impl RenamePlan {
    pub fn total_replacements(&self) -> usize {
        self.edits.iter().map(|e| e.2).sum()
    }

    pub fn to_json(&self, dry_run: bool) -> Json {
        Json::obj(vec![
            ("dryRun", Json::Bool(dry_run)),
            (
                "renamed",
                match &self.file_move {
                    Some((from, to)) => Json::obj(vec![("from", Json::str(from)), ("to", Json::str(to))]),
                    None => Json::Null,
                },
            ),
            (
                "changed",
                Json::Arr(
                    self.edits
                        .iter()
                        .map(|(p, _, n)| Json::obj(vec![("path", Json::str(p)), ("replacements", Json::Int(*n as i64))]))
                        .collect(),
                ),
            ),
            ("totalReplacements", Json::Int(self.total_replacements() as i64)),
        ])
    }
}

fn path_stem(path: &str) -> &str {
    if path.len() >= 3 && path.is_char_boundary(path.len() - 3) && path[path.len() - 3..].eq_ignore_ascii_case(".md") {
        &path[..path.len() - 3]
    } else {
        path
    }
}

/// Plan renaming note `old_title` to `new_title` across the vault.
///
/// * The note is found by exact path key first (`Projects/Alpha`), then by
///   title (`Alpha`); several notes sharing the title is an error.
/// * If `new_title` has no `/`, the file stays in its folder; otherwise the new
///   title is a vault-relative path.
/// * Links using the title form (`[[Alpha]]`) and the path form
///   (`[[Projects/Alpha]]`) are both rewritten, in their respective form.
/// * If no note matches, links are still rewritten (fixing dangling links).
pub fn plan_rename(files: &[NoteInput], old_title: &str, new_title: &str) -> Result<RenamePlan, String> {
    validate_title(new_title).map_err(|e| format!("invalid new title: {e}"))?;
    let new_title = new_title.trim();
    let old_key = normalize_key(old_title);
    if old_key.is_empty() {
        return Err("old title must not be empty".into());
    }

    let by_path: Vec<&NoteInput> = files.iter().filter(|f| normalize_key(&f.path) == old_key).collect();
    let candidates: Vec<&NoteInput> = if by_path.is_empty() {
        files.iter().filter(|f| normalize_key(&title_from_path(&f.path)) == old_key).collect()
    } else {
        by_path
    };
    if candidates.len() > 1 {
        let mut paths: Vec<&str> = candidates.iter().map(|f| f.path.as_str()).collect();
        paths.sort();
        return Err(format!("'{old_title}' is ambiguous ({}); use the note path", paths.join(", ")));
    }

    let mut pairs = vec![(old_title.to_string(), new_title.to_string())];
    let mut file_move = None;
    if let Some(note) = candidates.first() {
        let old_stem = path_stem(&note.path).to_string();
        let new_stem = if new_title.contains('/') {
            new_title.trim_start_matches('/').to_string()
        } else {
            match old_stem.rfind('/') {
                Some(i) => format!("{}/{}", &old_stem[..i], new_title),
                None => new_title.to_string(),
            }
        };
        if new_stem.split('/').any(|seg| seg.trim().is_empty() || seg == "." || seg == "..") {
            return Err(format!("new path '{new_stem}' is empty or points outside the vault"));
        }
        let new_path = format!("{new_stem}.md");
        let new_key = normalize_key(&new_path);
        if new_key != normalize_key(&note.path) && files.iter().any(|f| normalize_key(&f.path) == new_key) {
            return Err(format!("a note already exists at '{new_path}'"));
        }
        let old_title_of_note = title_from_path(&note.path);
        let new_title_of_note = title_from_path(&new_path);
        pairs = vec![(old_title_of_note, new_title_of_note), (old_stem.clone(), new_stem.clone())];
        if new_path != note.path {
            file_move = Some((note.path.clone(), new_path));
        }
    }

    let mut edits = Vec::new();
    let mut sorted: Vec<&NoteInput> = files.iter().collect();
    sorted.sort_by(|a, b| a.path.cmp(&b.path));
    for f in sorted {
        let outcome = rename_wikilinks_many(&f.content, &pairs).map_err(|e| e.to_string())?;
        if outcome.replacements > 0 {
            edits.push((f.path.clone(), outcome.text, outcome.replacements));
        }
    }
    Ok(RenamePlan { file_move, edits })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn files() -> Vec<NoteInput> {
        vec![
            NoteInput { path: "Projects/Alpha.md".into(), content: "# Alpha\nSee [[Beta]]".into() },
            NoteInput { path: "Beta.md".into(), content: "[[alpha]] [[Projects/Alpha|pa]] `[[Alpha]]`".into() },
        ]
    }

    #[test]
    fn analyze_produces_keys_and_html() {
        let n = analyze_note("Projects/My Note.md", "Hi [[X]] #t");
        assert_eq!(n.title, "My Note");
        assert_eq!(n.key, "projects/my note");
        assert_eq!(n.title_key, "my note");
        assert_eq!(n.tags, vec!["t"]);
        assert_eq!(n.links[0].key, "x");
        assert!(n.html.starts_with("<p>Hi <a class=\"wikilink\""));
    }

    #[test]
    fn json_contract_shape() {
        let notes = analyze_vault(&files());
        let j = vault_to_json(&notes).to_string_compact();
        assert!(j.starts_with(r#"{"version":1,"notes":[{"path":"Beta.md","title":"Beta","key":"beta","titleKey":"beta","#));
        assert!(j.contains(r#""links":[{"target":"alpha","key":"alpha","heading":null,"display":null,"line":1}"#));
    }

    #[test]
    fn plan_rename_moves_file_and_rewrites_both_forms() {
        let plan = plan_rename(&files(), "alpha", "Gamma").unwrap();
        assert_eq!(plan.file_move, Some(("Projects/Alpha.md".into(), "Projects/Gamma.md".into())));
        assert_eq!(plan.edits.len(), 1);
        assert_eq!(plan.edits[0].1, "[[Gamma]] [[Projects/Gamma|pa]] `[[Alpha]]`");
        assert_eq!(plan.total_replacements(), 2);
    }

    #[test]
    fn plan_rename_detects_conflicts_and_ambiguity() {
        let mut f = files();
        assert!(plan_rename(&f, "Alpha", "../Escape").unwrap_err().contains("outside"));
        f.push(NoteInput { path: "Projects/Beta.md".into(), content: String::new() });
        assert!(plan_rename(&f, "Alpha", "Beta").unwrap_err().contains("already exists"));
        f.push(NoteInput { path: "Other/Alpha.md".into(), content: String::new() });
        assert!(plan_rename(&f, "Alpha", "Z").unwrap_err().contains("ambiguous"));
        assert!(plan_rename(&f, "Other/Alpha", "Z").is_ok());
    }
}
