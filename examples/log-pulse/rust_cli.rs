#[path = "core/parse_core.rs"]
mod parse_core;

use std::io::{self, Read};

fn escape_json(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out
}

fn main() {
    let mut buf = String::new();
    if io::stdin().read_to_string(&mut buf).is_err() {
        std::process::exit(1);
    }
    let lines: Vec<&str> = buf.lines().collect();
    let (entries, invalid_count) = parse_core::filter_valid_logs(&lines);
    let mut items = Vec::with_capacity(entries.len());
    for e in &entries {
        items.push(format!(
            "{{\"timestamp\":\"{}\",\"level\":\"{}\",\"service\":\"{}\",\"status\":{},\"latency_ms\":{}}}",
            escape_json(&e.timestamp),
            escape_json(&e.level),
            escape_json(&e.service),
            e.status,
            e.latency_ms,
        ));
    }
    println!(
        "{{\"entries\":[{}],\"invalid_count\":{}}}",
        items.join(","),
        invalid_count
    );
}

#[cfg(test)]
mod tests {
    use super::parse_core::{filter_valid_logs, is_error_entry, parse_log_line};

    #[test]
    fn parses_valid_and_rejects_bad_lines() {
        let e = parse_log_line("2026-04-10T12:00:00Z|ERROR|auth|503|1200").expect("valid");
        assert!(is_error_entry(&e));
        assert!(parse_log_line("2026-04-10T12:00:00Z|error|auth|500|10").is_err());
        assert!(parse_log_line("2026-13-10T12:00:00Z|INFO|auth|200|10").is_err());
    }

    #[test]
    fn filters_blanks_and_counts_invalids() {
        let (entries, invalid) = filter_valid_logs(&[
            "2026-04-10T12:00:00Z|INFO|api|200|45",
            "   ",
            "corrupt-line",
            "2026-04-10T12:00:01Z|WARN|api|502|800",
        ]);
        assert_eq!(entries.len(), 2);
        assert_eq!(invalid, 1);
        assert!(!is_error_entry(&entries[0]));
        assert!(is_error_entry(&entries[1]));
    }
}
