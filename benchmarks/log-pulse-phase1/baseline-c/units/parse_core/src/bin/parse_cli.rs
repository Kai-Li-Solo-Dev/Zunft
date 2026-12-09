//! Thin I/O shell around `parse_core` (not part of the pure core).
//! Reads log lines from stdin and prints
//! `{"entries": [LogEntry...], "invalid_count": N}` as JSON on stdout.

use parse_core::{filter_valid_logs, LogEntry};
use std::io::{self, Read};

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
        "{{\"timestamp\": {}, \"level\": {}, \"service\": {}, \"status\": {}, \"latency_ms\": {}}}",
        json_string(&e.timestamp),
        json_string(&e.level),
        json_string(&e.service),
        e.status,
        e.latency_ms
    )
}

fn main() {
    let mut input = String::new();
    if let Err(err) = io::stdin().read_to_string(&mut input) {
        eprintln!("parse_cli: failed to read stdin: {err}");
        std::process::exit(1);
    }
    let lines: Vec<&str> = input.lines().collect();
    let (entries, invalid_count) = filter_valid_logs(&lines);
    let items: Vec<String> = entries.iter().map(entry_json).collect();
    println!(
        "{{\"entries\": [{}], \"invalid_count\": {}}}",
        items.join(", "),
        invalid_count
    );
}
