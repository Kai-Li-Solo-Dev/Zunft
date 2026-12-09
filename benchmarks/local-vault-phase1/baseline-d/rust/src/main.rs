//! notes-engine CLI.
//!
//!   notes-engine index <vault-dir>            vault -> index JSON (stdout)
//!   notes-engine render <file.md>             Markdown -> HTML (stdout)
//!   notes-engine rename-body <old> <new>      body on stdin -> {"body","replacements"} JSON

use std::fs;
use std::io::{self, Read};
use std::path::Path;
use std::process::ExitCode;

use notes_engine::index::{build_index, index_json};
use notes_engine::json::Json;
use notes_engine::markdown::render_markdown;
use notes_engine::rename::rename_wikilinks;
use notes_engine::vault::read_vault;

const USAGE: &str = "usage:
  notes-engine index <vault-dir>
  notes-engine render <file.md>
  notes-engine rename-body <old-title> <new-title>   (body on stdin)";

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let refs: Vec<&str> = args.iter().map(String::as_str).collect();
    match run(&refs) {
        Ok(out) => {
            print!("{out}");
            ExitCode::SUCCESS
        }
        Err(msg) => {
            eprintln!("notes-engine: {msg}");
            ExitCode::from(if msg == USAGE { 2 } else { 1 })
        }
    }
}

fn run(args: &[&str]) -> Result<String, String> {
    match args {
        ["index", dir] => {
            let files = read_vault(Path::new(dir)).map_err(|e| format!("reading {dir}: {e}"))?;
            let notes = build_index(&files);
            Ok(format!("{}\n", index_json(&notes).to_json_string()))
        }
        ["render", file] => {
            let src = fs::read_to_string(file).map_err(|e| format!("reading {file}: {e}"))?;
            Ok(render_markdown(&src))
        }
        ["rename-body", old, new] => {
            let mut body = String::new();
            io::stdin()
                .read_to_string(&mut body)
                .map_err(|e| format!("reading stdin: {e}"))?;
            let outcome = rename_wikilinks(&body, old, new).map_err(|e| e.to_string())?;
            let json = Json::Obj(vec![
                ("body", Json::Str(outcome.body)),
                ("replacements", Json::Num(outcome.replacements as i64)),
            ]);
            Ok(format!("{}\n", json.to_json_string()))
        }
        _ => Err(USAGE.to_string()),
    }
}
