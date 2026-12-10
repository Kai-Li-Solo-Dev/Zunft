//! vault_bridge: thin pure adapter turning (relative path, body) pairs into JSON
//! records for the TypeScript layer. No disk I/O here (see main.rs).

use link_core::{extract_links_and_tags, normalize_note_key, rewrite_renamed_links};
use md_core::render_markdown;

/// JSON string literal with escaping.
pub fn json_str(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

/// Title of a note = file stem of its relative path.
pub fn title_from_path(rel_path: &str) -> String {
    let p = rel_path.replace('\\', "/");
    let file = p.rsplit('/').next().unwrap_or(&p);
    file.strip_suffix(".md").or_else(|| file.strip_suffix(".MD")).unwrap_or(file).to_string()
}

/// Parse one note into a JSON object:
/// `{path,title,key,body,html,links:[{target,normalized,display}],tags:[..]}`.
pub fn note_to_json(rel_path: &str, body: &str) -> String {
    let rel = rel_path.replace('\\', "/");
    let lt = extract_links_and_tags(body);
    let links: Vec<String> = lt
        .links
        .iter()
        .map(|l| {
            format!(
                "{{\"target\":{},\"normalized\":{},\"display\":{}}}",
                json_str(&l.target),
                json_str(&l.normalized),
                json_str(&l.display)
            )
        })
        .collect();
    let tags: Vec<String> = lt.tags.iter().map(|t| json_str(t)).collect();
    format!(
        "{{\"path\":{},\"title\":{},\"key\":{},\"body\":{},\"html\":{},\"links\":[{}],\"tags\":[{}]}}",
        json_str(&rel),
        json_str(&title_from_path(&rel)),
        json_str(&normalize_note_key(&rel)),
        json_str(body),
        json_str(&render_markdown(body)),
        links.join(","),
        tags.join(",")
    )
}

/// Parse a whole vault (`(rel_path, body)` pairs) into a JSON array.
pub fn vault_to_json(notes: &[(String, String)]) -> String {
    let items: Vec<String> = notes.iter().map(|(p, b)| note_to_json(p, b)).collect();
    format!("[{}]", items.join(","))
}

/// Compute a rename plan: `{"old":..,"new":..,"changed":[{path,body,count}]}`.
/// Only notes whose body actually changes are listed.
pub fn rename_to_json(notes: &[(String, String)], old_title: &str, new_title: &str) -> String {
    let changed: Vec<String> = notes
        .iter()
        .filter_map(|(p, b)| {
            let (nb, n) = rewrite_renamed_links(b, old_title, new_title);
            (n > 0).then(|| {
                format!(
                    "{{\"path\":{},\"body\":{},\"count\":{}}}",
                    json_str(&p.replace('\\', "/")),
                    json_str(&nb),
                    n
                )
            })
        })
        .collect();
    format!(
        "{{\"old\":{},\"new\":{},\"changed\":[{}]}}",
        json_str(old_title),
        json_str(new_title),
        changed.join(",")
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn json_escaping() {
        assert_eq!(json_str("a\"b\\c\nd\u{1}"), "\"a\\\"b\\\\c\\nd\\u0001\"");
    }

    #[test]
    fn titles() {
        assert_eq!(title_from_path("Projects/Project Alpha.md"), "Project Alpha");
        assert_eq!(title_from_path("Home.md"), "Home");
    }

    #[test]
    fn note_json_shape() {
        let j = note_to_json("Home.md", "See [[A|b]] #t");
        assert!(j.starts_with("{\"path\":\"Home.md\",\"title\":\"Home\",\"key\":\"home\""));
        assert!(j.contains("\"links\":[{\"target\":\"A\",\"normalized\":\"a\",\"display\":\"b\"}]"));
        assert!(j.ends_with("\"tags\":[\"t\"]}"));
    }

    #[test]
    fn rename_json_lists_only_changed() {
        let notes = vec![
            ("Home.md".to_string(), "[[Project Alpha|Alpha]]".to_string()),
            ("Other.md".to_string(), "nothing".to_string()),
        ];
        assert_eq!(
            rename_to_json(&notes, "Project Alpha", "Beta"),
            "{\"old\":\"Project Alpha\",\"new\":\"Beta\",\"changed\":[{\"path\":\"Home.md\",\"body\":\"[[Beta|Alpha]]\",\"count\":1}]}"
        );
    }
}
