//! count_core CLI: reads newline-separated file paths on stdin (or as
//! arguments), counts each file with a known language, and prints a JSON
//! array of `{"path","language","blanks","comments","code","lines"}` records.
//! Files with unknown extensions are skipped; unreadable files are reported
//! on stderr and skipped.

use count_core::{count_source, detect_syntax_for_path, json_escape};
use std::io::{self, Read, Write};

fn main() {
    let mut paths: Vec<String> = std::env::args().skip(1).collect();
    if paths.is_empty() {
        let mut input = String::new();
        if let Err(e) = io::stdin().read_to_string(&mut input) {
            eprintln!("count_core: reading stdin: {e}");
            std::process::exit(1);
        }
        paths = input.lines().map(str::trim).filter(|l| !l.is_empty()).map(String::from).collect();
    }

    let mut records = Vec::new();
    for path in &paths {
        let Some(syn) = detect_syntax_for_path(path) else { continue };
        let bytes = match std::fs::read(path) {
            Ok(b) => b,
            Err(e) => {
                eprintln!("count_core: {path}: {e}");
                continue;
            }
        };
        let src = String::from_utf8_lossy(&bytes);
        let s = count_source(&src, &syn);
        records.push(format!(
            "{{\"path\":\"{}\",\"language\":\"{}\",\"blanks\":{},\"comments\":{},\"code\":{},\"lines\":{}}}",
            json_escape(path),
            json_escape(syn.name),
            s.blanks,
            s.comments,
            s.code,
            s.lines
        ));
    }

    let out = format!("[{}]\n", records.join(","));
    io::stdout().write_all(out.as_bytes()).expect("write stdout");
}
