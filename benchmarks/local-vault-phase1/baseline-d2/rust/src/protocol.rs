//! JSON wire format between the Rust engine and the TypeScript layer.

use crate::json::{parse, Json};
use crate::note::NoteRecord;

fn s(v: &str) -> Json {
    Json::Str(v.to_string())
}

fn obj(pairs: Vec<(&str, Json)>) -> Json {
    Json::Obj(pairs.into_iter().map(|(k, v)| (k.to_string(), v)).collect())
}

/// `{"notes":[{path,title,key,body,html,links:[{target,display}],tags:[..]}]}`
pub fn notes_to_json(notes: &[NoteRecord]) -> Json {
    let items = notes
        .iter()
        .map(|n| {
            obj(vec![
                ("path", s(&n.path)),
                ("title", s(&n.title)),
                ("key", s(&n.key)),
                ("body", s(&n.body)),
                ("html", s(&n.html)),
                (
                    "links",
                    Json::Arr(
                        n.links
                            .iter()
                            .map(|l| obj(vec![("target", s(&l.target)), ("display", s(&l.display))]))
                            .collect(),
                    ),
                ),
                ("tags", Json::Arr(n.tags.iter().map(|t| s(t)).collect())),
            ])
        })
        .collect();
    obj(vec![("notes", Json::Arr(items))])
}

/// Parse `{"notes":[{"path":..,"body":..}]}` into (path, body) pairs.
pub fn parse_bodies(src: &str) -> Result<Vec<(String, String)>, String> {
    let v = parse(src)?;
    let arr = v
        .get("notes")
        .and_then(Json::as_array)
        .ok_or_else(|| "missing 'notes' array".to_string())?;
    arr.iter()
        .map(|n| {
            let path = n.get("path").and_then(Json::as_str).ok_or_else(|| "note.path missing".to_string())?;
            let body = n.get("body").and_then(Json::as_str).ok_or_else(|| "note.body missing".to_string())?;
            Ok((path.to_string(), body.to_string()))
        })
        .collect()
}

/// `{"notes":[{"path","body","replaced"}]}`
pub fn rename_result_to_json(items: &[(String, String, usize)]) -> Json {
    let notes = items
        .iter()
        .map(|(path, body, replaced)| {
            obj(vec![
                ("path", s(path)),
                ("body", s(body)),
                ("replaced", Json::Num(*replaced as f64)),
            ])
        })
        .collect();
    obj(vec![("notes", Json::Arr(notes))])
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::note::build_note;

    #[test]
    fn notes_json_shape() {
        let n = build_note("A.md", "[[B|bee]] #t");
        let v = parse(&notes_to_json(&[n]).to_string()).unwrap();
        let first = &v.get("notes").and_then(Json::as_array).unwrap()[0];
        assert_eq!(first.get("title").and_then(Json::as_str), Some("A"));
        assert_eq!(first.get("tags").and_then(Json::as_array).unwrap().len(), 1);
        let link = &first.get("links").and_then(Json::as_array).unwrap()[0];
        assert_eq!(link.get("display").and_then(Json::as_str), Some("bee"));
    }

    #[test]
    fn parses_rename_input() {
        let got = parse_bodies(r#"{"notes":[{"path":"a.md","body":"x"}]}"#).unwrap();
        assert_eq!(got, vec![("a.md".to_string(), "x".to_string())]);
        assert!(parse_bodies("{}").is_err());
    }
}
