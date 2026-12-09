//! Thin I/O adapter around `parse_core` (not part of the pure core).
//!
//! Reads pipe-delimited log lines from stdin and writes one JSON object to stdout:
//! `{"entries": [LogEntry, ...], "invalid_count": N}`

use parse_core::{filter_valid_logs, LogEntry};
use std::io::{self, Read, Write};

fn json_string(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn entry_json(e: &LogEntry) -> String {
    format!(
        "{{\"timestamp\":{},\"level\":{},\"service\":{},\"status\":{},\"latency_ms\":{}}}",
        json_string(&e.timestamp),
        json_string(&e.level),
        json_string(&e.service),
        e.status,
        e.latency_ms
    )
}

fn main() -> io::Result<()> {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let lines: Vec<&str> = input.lines().collect();
    let (entries, invalid_count) = filter_valid_logs(&lines);
    let body: Vec<String> = entries.iter().map(entry_json).collect();
    let mut stdout = io::stdout().lock();
    writeln!(
        stdout,
        "{{\"entries\":[{}],\"invalid_count\":{}}}",
        body.join(","),
        invalid_count
    )
}
