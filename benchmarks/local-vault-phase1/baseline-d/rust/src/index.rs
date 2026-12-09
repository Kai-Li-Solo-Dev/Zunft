//! Builds the vault index from source files (pure: no disk access) and
//! serializes it to the JSON contract consumed by the TypeScript layer.

use std::collections::BTreeSet;

use crate::json::Json;
use crate::links::{extract_tags, extract_wikilinks, WikiLink};
use crate::markdown::render_markdown;

pub const INDEX_VERSION: i64 = 1;

/// A file already read into memory. `path` is relative to the vault root with `/` separators.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SourceFile {
    pub path: String,
    pub contents: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NoteRecord {
    pub path: String,
    pub title: String,
    pub body: String,
    pub html: String,
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}

/// Title is the file name without its `.md` extension.
pub fn title_from_path(path: &str) -> String {
    let file = path.rsplit('/').next().unwrap_or(path);
    if file.to_ascii_lowercase().ends_with(".md") {
        file[..file.len() - 3].to_string()
    } else {
        file.to_string()
    }
}

/// Builds one record per file, sorted by path (byte order).
/// Tags are lowercased, de-duplicated and sorted.
pub fn build_index(files: &[SourceFile]) -> Vec<NoteRecord> {
    let mut sorted: Vec<&SourceFile> = files.iter().collect();
    sorted.sort_by(|a, b| a.path.cmp(&b.path));
    sorted
        .into_iter()
        .map(|f| {
            let tags: BTreeSet<String> = extract_tags(&f.contents)
                .into_iter()
                .map(|t| t.name)
                .collect();
            NoteRecord {
                path: f.path.clone(),
                title: title_from_path(&f.path),
                body: f.contents.clone(),
                html: render_markdown(&f.contents),
                links: extract_wikilinks(&f.contents),
                tags: tags.into_iter().collect(),
            }
        })
        .collect()
}

/// JSON contract:
/// `{"version":1,"notes":[{"path","title","body","html","links":[{"target","anchor","alias","line","start","end"}],"tags":[...]}]}`
/// `line` is 1-based; `start`/`end` are byte offsets into `body`; `anchor` and `alias` may be null.
pub fn index_json(notes: &[NoteRecord]) -> Json {
    Json::Obj(vec![
        ("version", Json::Num(INDEX_VERSION)),
        ("notes", Json::Arr(notes.iter().map(note_json).collect())),
    ])
}

fn note_json(n: &NoteRecord) -> Json {
    Json::Obj(vec![
        ("path", Json::Str(n.path.clone())),
        ("title", Json::Str(n.title.clone())),
        ("body", Json::Str(n.body.clone())),
        ("html", Json::Str(n.html.clone())),
        ("links", Json::Arr(n.links.iter().map(link_json).collect())),
        (
            "tags",
            Json::Arr(n.tags.iter().cloned().map(Json::Str).collect()),
        ),
    ])
}

fn link_json(l: &WikiLink) -> Json {
    Json::Obj(vec![
        ("target", Json::Str(l.target.clone())),
        ("anchor", opt_str(&l.anchor)),
        ("alias", opt_str(&l.alias)),
        ("line", Json::Num(l.line as i64)),
        ("start", Json::Num(l.start as i64)),
        ("end", Json::Num(l.end as i64)),
    ])
}

fn opt_str(v: &Option<String>) -> Json {
    match v {
        Some(s) => Json::Str(s.clone()),
        None => Json::Null,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn file(path: &str, contents: &str) -> SourceFile {
        SourceFile {
            path: path.to_string(),
            contents: contents.to_string(),
        }
    }

    #[test]
    fn sorts_by_path_and_derives_titles() {
        let recs = build_index(&[
            file("z.md", "# Z"),
            file("sub/a.md", "# A #t #T"),
        ]);
        assert_eq!(recs[0].path, "sub/a.md");
        assert_eq!(recs[0].title, "a");
        assert_eq!(recs[0].tags, vec!["t".to_string()]);
        assert_eq!(recs[1].title, "z");
    }

    #[test]
    fn json_contract_shape() {
        let recs = build_index(&[file("n.md", "[[Other|o]]")]);
        let json = index_json(&recs).to_json_string();
        assert_eq!(
            json,
            "{\"version\":1,\"notes\":[{\"path\":\"n.md\",\"title\":\"n\",\"body\":\"[[Other|o]]\",\"html\":\"<p><a class=\\\"wikilink\\\" href=\\\"other.html\\\" data-target=\\\"Other\\\">o</a></p>\\n\",\"links\":[{\"target\":\"Other\",\"anchor\":null,\"alias\":\"o\",\"line\":1,\"start\":0,\"end\":11}],\"tags\":[]}]}"
        );
    }
}
