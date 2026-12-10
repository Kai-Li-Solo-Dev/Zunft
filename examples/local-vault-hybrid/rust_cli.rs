#[path = "core/link_core.rs"]
pub mod link_core;
#[path = "core/md_core.rs"]
pub mod md_core;

use std::env;
use std::fs;
use std::path::Path;

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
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

fn json_str_array(items: &[String]) -> String {
    let inner: Vec<String> = items.iter().map(|s| json_escape(s)).collect();
    format!("[{}]", inner.join(","))
}

fn json_links_array(links: &[link_core::WikiLink]) -> String {
    let inner: Vec<String> = links
        .iter()
        .map(|l| {
            format!(
                "{{\"target\":{},\"normalized\":{},\"display\":{}}}",
                json_escape(&l.target),
                json_escape(&l.normalized),
                json_escape(&l.display),
            )
        })
        .collect();
    format!("[{}]", inner.join(","))
}

fn parse_note_json(path: &Path) -> Result<String, String> {
    let raw = fs::read_to_string(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let file_name = path
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or("untitled.md");
    let title = path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("untitled");
    let key = link_core::normalize_note_key(file_name);
    let meta = link_core::extract_links_and_tags(&raw);
    let html = md_core::render_markdown(&raw);
    Ok(format!(
        "{{\"key\":{},\"title\":{},\"body\":{},\"links\":{},\"tags\":{},\"html\":{}}}",
        json_escape(&key),
        json_escape(title),
        json_escape(&raw),
        json_links_array(&meta.links),
        json_str_array(&meta.tags),
        json_escape(&html),
    ))
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 3 {
        eprintln!("Usage: rust_cli <render|parse|scan|rename> <path> [old_title new_title]");
        std::process::exit(2);
    }
    match args[1].as_str() {
        "render" => {
            let src = fs::read_to_string(&args[2]).unwrap_or_else(|e| {
                eprintln!("Error: {e}");
                std::process::exit(1);
            });
            print!("{}", md_core::render_markdown(&src));
        }
        "parse" => match parse_note_json(Path::new(&args[2])) {
            Ok(j) => println!("{j}"),
            Err(e) => {
                eprintln!("Error: {e}");
                std::process::exit(1);
            }
        },
        "scan" => {
            let mut entries: Vec<_> = fs::read_dir(&args[2])
                .unwrap_or_else(|e| {
                    eprintln!("Error: {e}");
                    std::process::exit(1);
                })
                .filter_map(|r| r.ok().map(|e| e.path()))
                .filter(|p| p.extension().and_then(|s| s.to_str()) == Some("md"))
                .collect();
            entries.sort();
            let items: Vec<String> = entries
                .iter()
                .map(|p| parse_note_json(p).unwrap())
                .collect();
            println!("[{}]", items.join(","));
        }
        "rename" => {
            if args.len() < 5 {
                eprintln!("Usage: rust_cli rename <file.md> <old_title> <new_title>");
                std::process::exit(2);
            }
            let src = fs::read_to_string(&args[2]).unwrap();
            let updated = link_core::rewrite_renamed_links(&src, &args[3], &args[4]);
            fs::write(&args[2], &updated).unwrap();
            print!("{updated}");
        }
        other => {
            eprintln!("Unknown command: {other}");
            std::process::exit(2);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{link_core, md_core};

    #[test]
    fn test_markdown_and_links_roundtrip() {
        let doc = "# Home\n####### seven\n\nSee [[Project Alpha|Alpha]] and `[[Ignored]]` #index #rust\n```rust\nlet x = \"[[Code]] #fake\";\n```\n- one\n- two";
        let html = md_core::render_markdown(doc);
        assert!(html.contains("<h1>Home</h1>"));
        assert!(html.contains("<p>####### seven</p>"));
        assert!(html.contains("data-target=\"project alpha\""));
        assert!(html.contains("<code>[[Ignored]]</code>"));
        assert!(html.contains("<pre><code class=\"language-rust\">"));
        assert!(html.contains("<ul><li>one</li>\n<li>two</li>\n</ul>"));

        let meta = link_core::extract_links_and_tags(doc);
        assert_eq!(meta.links.len(), 1);
        assert_eq!(meta.links[0].normalized, "project alpha");
        assert_eq!(meta.tags, vec!["index".to_string(), "rust".to_string()]);

        let renamed = link_core::rewrite_renamed_links(doc, "Project Alpha", "Project Beta");
        assert!(renamed.contains("[[Project Beta|Alpha]]"));
        assert!(renamed.contains("`[[Ignored]]`"));
        assert!(renamed.contains("let x = \"[[Code]] #fake\";"));
    }
}
