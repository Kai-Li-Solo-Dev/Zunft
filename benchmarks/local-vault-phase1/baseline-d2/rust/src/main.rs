//! `notes-engine` CLI. Subcommands:
//!   scan <dir>                 print all notes of a vault as JSON
//!   render                     read Markdown on stdin, print HTML
//!   rename <old> <new>         read {"notes":[{path,body}]} on stdin, print rewritten bodies as JSON

use std::io::{self, Read};
use std::path::Path;
use std::process::exit;

use notes_engine::note::{build_note, NoteRecord};
use notes_engine::protocol;
use notes_engine::rename::rename_wikilinks;
use notes_engine::vault::read_vault;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if let Err(msg) = run(&args) {
        eprintln!("notes-engine: {}", msg);
        exit(2);
    }
}

fn read_stdin() -> Result<String, String> {
    let mut buf = String::new();
    io::stdin().read_to_string(&mut buf).map_err(|e| e.to_string())?;
    Ok(buf)
}

fn run(args: &[String]) -> Result<(), String> {
    match args.first().map(String::as_str) {
        Some("scan") => {
            let dir = args.get(1).ok_or("usage: notes-engine scan <dir>")?;
            let files = read_vault(Path::new(dir)).map_err(|e| e.to_string())?;
            let notes: Vec<NoteRecord> = files.iter().map(|f| build_note(&f.path, &f.body)).collect();
            println!("{}", protocol::notes_to_json(&notes));
            Ok(())
        }
        Some("render") => {
            let src = read_stdin()?;
            print!("{}", notes_engine::markdown::render_html(&src));
            Ok(())
        }
        Some("rename") => {
            let old = args.get(1).ok_or("usage: notes-engine rename <old> <new>")?;
            let new = args.get(2).ok_or("usage: notes-engine rename <old> <new>")?;
            let bodies = protocol::parse_bodies(&read_stdin()?)?;
            let mut items = Vec::with_capacity(bodies.len());
            for (path, body) in bodies {
                let outcome = rename_wikilinks(&body, old, new).map_err(|e| e.to_string())?;
                items.push((path, outcome.body, outcome.replaced));
            }
            println!("{}", protocol::rename_result_to_json(&items));
            Ok(())
        }
        _ => Err("usage: notes-engine <scan <dir> | render | rename <old> <new>>".to_string()),
    }
}
