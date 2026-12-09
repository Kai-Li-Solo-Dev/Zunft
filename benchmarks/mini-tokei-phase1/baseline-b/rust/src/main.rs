//! loccount: reads relative file paths (one per line) on stdin, counts each
//! file of a known language and writes one TSV record per file to stdout:
//!
//!     language<TAB>lines<TAB>code<TAB>comments<TAB>blanks<TAB>path
//!
//! Usage: loccount [root]   (paths on stdin are resolved against root, default ".")
//! Files of unknown language are skipped silently; unreadable files are
//! reported on stderr and skipped.

use std::io::{self, BufRead, BufWriter, Write};
use std::path::Path;

use loccount::{count, language_for_path};

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() > 1 {
        eprintln!("usage: loccount [root] < paths");
        std::process::exit(2);
    }
    let root = Path::new(args.first().map(String::as_str).unwrap_or("."));
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = BufWriter::new(stdout.lock());
    for line in stdin.lock().lines() {
        let rel = match line {
            Ok(l) => l.trim_end_matches('\r').to_string(),
            Err(e) => {
                eprintln!("loccount: reading stdin: {e}");
                std::process::exit(1);
            }
        };
        if rel.is_empty() {
            continue;
        }
        let Some(lang) = language_for_path(&rel) else {
            continue;
        };
        let bytes = match std::fs::read(root.join(&rel)) {
            Ok(b) => b,
            Err(e) => {
                eprintln!("loccount: {rel}: {e}");
                continue;
            }
        };
        let c = count(&String::from_utf8_lossy(&bytes), &lang.syntax);
        if let Err(e) = writeln!(
            out,
            "{}\t{}\t{}\t{}\t{}\t{}",
            lang.name, c.lines, c.code, c.comments, c.blanks, rel
        ) {
            eprintln!("loccount: writing stdout: {e}");
            std::process::exit(1);
        }
    }
}
