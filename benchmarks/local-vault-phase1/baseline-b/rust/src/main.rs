//! `vault-core` CLI — the only place that touches the filesystem.
//!
//! ```text
//! vault-core parse  <VAULT_DIR> [--pretty]              vault JSON (schema v1) on stdout
//! vault-core render [FILE|-]                            HTML fragment on stdout
//! vault-core extract [FILE|-] [--pretty]                {"links":[..],"tags":[..]}
//! vault-core rename <VAULT_DIR> <OLD> <NEW> [--dry-run] [--pretty]
//! ```

use std::fs;
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use vault_core::json::Json;
use vault_core::vault::link_to_json;
use vault_core::{analyze_vault, extract, plan_rename, render_html, vault_to_json, NoteInput};

const USAGE: &str = "usage:
  vault-core parse <VAULT_DIR> [--pretty]
  vault-core render [FILE|-]
  vault-core extract [FILE|-] [--pretty]
  vault-core rename <VAULT_DIR> <OLD_TITLE> <NEW_TITLE> [--dry-run] [--pretty]";

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let pretty = args.iter().any(|a| a == "--pretty");
    let dry_run = args.iter().any(|a| a == "--dry-run");
    let pos: Vec<&str> = args.iter().filter(|a| !a.starts_with("--")).map(String::as_str).collect();
    match run(&pos, pretty, dry_run) {
        Ok(out) => {
            let mut stdout = io::stdout().lock();
            let _ = stdout.write_all(out.as_bytes());
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("vault-core: {e}");
            ExitCode::from(if e.starts_with("usage") { 2 } else { 1 })
        }
    }
}

fn emit(j: &Json, pretty: bool) -> String {
    let mut s = if pretty { j.to_string_pretty() } else { j.to_string_compact() };
    s.push('\n');
    s
}

fn run(pos: &[&str], pretty: bool, dry_run: bool) -> Result<String, String> {
    match pos {
        ["parse", dir] => {
            let files = read_vault(Path::new(dir))?;
            Ok(emit(&vault_to_json(&analyze_vault(&files)), pretty))
        }
        ["render"] | ["render", "-"] => Ok(render_html(&read_stdin()?)),
        ["render", file] => Ok(render_html(&read_file(Path::new(file))?)),
        ["extract", rest @ ..] if rest.len() <= 1 => {
            let src = match rest {
                [] | ["-"] => read_stdin()?,
                [file] => read_file(Path::new(file))?,
                _ => unreachable!(),
            };
            let e = extract(&src);
            let j = Json::obj(vec![
                ("links", Json::Arr(e.links.iter().map(link_to_json).collect())),
                ("tags", Json::Arr(e.tags.iter().map(Json::str).collect())),
            ]);
            Ok(emit(&j, pretty))
        }
        ["rename", dir, old, new] => {
            let root = Path::new(dir);
            let files = read_vault(root)?;
            let plan = plan_rename(&files, old, new)?;
            if !dry_run {
                for (path, content, _) in &plan.edits {
                    fs::write(root.join(path), content).map_err(|e| format!("cannot write {path}: {e}"))?;
                }
                if let Some((from, to)) = &plan.file_move {
                    let target = root.join(to);
                    if let Some(parent) = target.parent() {
                        fs::create_dir_all(parent).map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
                    }
                    fs::rename(root.join(from), &target).map_err(|e| format!("cannot rename {from} -> {to}: {e}"))?;
                }
            }
            Ok(emit(&plan.to_json(dry_run), pretty))
        }
        _ => Err(USAGE.to_string()),
    }
}

fn read_stdin() -> Result<String, String> {
    let mut buf = Vec::new();
    io::stdin().read_to_end(&mut buf).map_err(|e| format!("cannot read stdin: {e}"))?;
    Ok(String::from_utf8_lossy(&buf).into_owned())
}

fn read_file(path: &Path) -> Result<String, String> {
    let bytes = fs::read(path).map_err(|e| format!("cannot read {}: {e}", path.display()))?;
    Ok(String::from_utf8_lossy(&bytes).into_owned())
}

/// Recursively collect `*.md` files, skipping hidden entries (`.obsidian`, `.git`, ...).
fn read_vault(root: &Path) -> Result<Vec<NoteInput>, String> {
    if !root.is_dir() {
        return Err(format!("not a directory: {}", root.display()));
    }
    let mut paths = Vec::new();
    walk(root, &mut paths)?;
    paths.sort();
    let mut files = Vec::new();
    for p in paths {
        let rel = p.strip_prefix(root).map_err(|e| e.to_string())?;
        let rel = rel.components().map(|c| c.as_os_str().to_string_lossy().into_owned()).collect::<Vec<_>>().join("/");
        files.push(NoteInput { path: rel, content: read_file(&p)? });
    }
    Ok(files)
}

fn walk(dir: &Path, out: &mut Vec<PathBuf>) -> Result<(), String> {
    let entries = fs::read_dir(dir).map_err(|e| format!("cannot list {}: {e}", dir.display()))?;
    for entry in entries {
        let entry = entry.map_err(|e| e.to_string())?;
        let name = entry.file_name().to_string_lossy().into_owned();
        if name.starts_with('.') {
            continue;
        }
        let path = entry.path();
        let ft = entry.file_type().map_err(|e| e.to_string())?;
        if ft.is_dir() {
            walk(&path, out)?;
        } else if ft.is_file() && path.extension().map_or(false, |e| e.eq_ignore_ascii_case("md")) {
            out.push(path);
        }
    }
    Ok(())
}
