//! vault_bridge CLI (the only Rust code that touches the disk).
//!
//!   vault_bridge parse  <vault_dir>                 -> JSON array of parsed notes
//!   vault_bridge rename <vault_dir> <old> <new>     -> JSON rename plan (no writes)
//!   vault_bridge render <file.md>                   -> HTML

use std::fs;
use std::path::Path;
use std::process::ExitCode;

fn collect(root: &Path, dir: &Path, out: &mut Vec<(String, String)>) -> std::io::Result<()> {
    let mut entries: Vec<_> = fs::read_dir(dir)?.collect::<Result<_, _>>()?;
    entries.sort_by_key(|e| e.file_name());
    for e in entries {
        let path = e.path();
        let name = e.file_name().to_string_lossy().to_string();
        if name.starts_with('.') {
            continue;
        }
        if path.is_dir() {
            collect(root, &path, out)?;
        } else if name.to_lowercase().ends_with(".md") {
            let rel = path.strip_prefix(root).unwrap().to_string_lossy().replace('\\', "/");
            out.push((rel, fs::read_to_string(&path)?));
        }
    }
    Ok(())
}

fn read_vault(dir: &str) -> std::io::Result<Vec<(String, String)>> {
    let mut notes = Vec::new();
    let root = Path::new(dir);
    collect(root, root, &mut notes)?;
    notes.sort_by(|a, b| a.0.cmp(&b.0));
    Ok(notes)
}

fn run(args: &[String]) -> Result<String, String> {
    match args {
        [cmd, dir] if cmd == "parse" => {
            let notes = read_vault(dir).map_err(|e| e.to_string())?;
            Ok(vault_bridge::vault_to_json(&notes))
        }
        [cmd, dir, old, new] if cmd == "rename" => {
            let notes = read_vault(dir).map_err(|e| e.to_string())?;
            Ok(vault_bridge::rename_to_json(&notes, old, new))
        }
        [cmd, file] if cmd == "render" => {
            let body = fs::read_to_string(file).map_err(|e| e.to_string())?;
            Ok(md_core::render_markdown(&body))
        }
        _ => Err("usage: vault_bridge parse <dir> | rename <dir> <old> <new> | render <file.md>".into()),
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(s) => {
            println!("{}", s);
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("vault_bridge: {}", e);
            ExitCode::from(2)
        }
    }
}
