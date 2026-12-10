//! `notes-engine` CLI: the only place that touches the filesystem.
//!
//! Commands (all output goes to stdout; nothing is ever written to disk):
//!   notes-engine render [FILE]               Markdown -> HTML (stdin if no FILE)
//!   notes-engine parse <VAULT_DIR>           JSON: {"notes":[...]}
//!   notes-engine rename <VAULT_DIR> <OLD> <NEW>
//!                                            JSON: {"old","new","changes":[...]}

use std::fs;
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use notes_engine::{parse_note, rename_in_notes, rename_to_json, render_html, vault_to_json};

const USAGE: &str = "usage:\n  notes-engine render [FILE]\n  notes-engine parse <VAULT_DIR>\n  notes-engine rename <VAULT_DIR> <OLD_TITLE> <NEW_TITLE>";

/// Recursively collects `.md` files (skipping dot-directories), sorted by relative path.
fn collect_markdown(root: &Path) -> io::Result<Vec<(String, String)>> {
    let mut files: Vec<PathBuf> = Vec::new();
    let mut stack = vec![root.to_path_buf()];
    while let Some(dir) = stack.pop() {
        for entry in fs::read_dir(&dir)? {
            let entry = entry?;
            let name = entry.file_name().to_string_lossy().to_string();
            if name.starts_with('.') {
                continue;
            }
            let path = entry.path();
            let ft = entry.file_type()?;
            if ft.is_dir() {
                stack.push(path);
            } else if ft.is_file() && name.to_ascii_lowercase().ends_with(".md") {
                files.push(path);
            }
        }
    }
    let mut out = Vec::new();
    for f in files {
        let rel = f.strip_prefix(root).unwrap_or(&f);
        let rel = rel.components().map(|c| c.as_os_str().to_string_lossy().to_string()).collect::<Vec<_>>().join("/");
        let body = fs::read_to_string(&f)?;
        out.push((rel, body));
    }
    out.sort_by(|a, b| a.0.cmp(&b.0));
    Ok(out)
}

fn run(args: &[String]) -> Result<String, String> {
    match args.first().map(String::as_str) {
        Some("render") => {
            let src = match args.get(1) {
                Some(p) => fs::read_to_string(p).map_err(|e| format!("{p}: {e}"))?,
                None => {
                    let mut s = String::new();
                    io::stdin().read_to_string(&mut s).map_err(|e| e.to_string())?;
                    s
                }
            };
            Ok(render_html(&src))
        }
        Some("parse") if args.len() == 2 => {
            let files = collect_markdown(Path::new(&args[1])).map_err(|e| format!("{}: {e}", args[1]))?;
            let notes: Vec<_> = files.iter().map(|(p, b)| parse_note(p, b)).collect();
            Ok(vault_to_json(&notes) + "\n")
        }
        Some("rename") if args.len() == 4 => {
            let files = collect_markdown(Path::new(&args[1])).map_err(|e| format!("{}: {e}", args[1]))?;
            let changes = rename_in_notes(files.iter().map(|(p, b)| (p.as_str(), b.as_str())), &args[2], &args[3])
                .map_err(|e| format!("invalid rename: {e}"))?;
            Ok(rename_to_json(&args[2], &args[3], &changes) + "\n")
        }
        _ => Err(USAGE.to_string()),
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(out) => {
            let _ = io::stdout().write_all(out.as_bytes());
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("{e}");
            ExitCode::from(2)
        }
    }
}
