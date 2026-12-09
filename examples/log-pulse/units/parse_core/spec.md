# parse_core Specification

## Goal
- Provide the pure, deterministic Rust log line parser and error classifier for `log-pulse`.

## Requirements
1. **`parse_log_line(line: &str) -> Result<LogEntry, String>`**: Split `line` on `|` into exactly 5 fields (`timestamp|level|service|status|latency_ms`), trimming surrounding whitespace on each field. Validate `timestamp` is a strict 20-char UTC ISO-8601 string `YYYY-MM-DDTHH:MM:SSZ` (digits at year/month/day/hour/min/sec positions, separators `-`, `-`, `T`, `:`, `:`, `Z`, with month `01..=12`, day `01..=31`, hour `00..=23`, minute `00..=59`, second `00..=59`); `level` is exact uppercase in `{"DEBUG", "INFO", "WARN", "ERROR"}` (case-sensitive); `service` is non-empty after trim and contains no whitespace; `status` parses as `u16` in `100..=599`; `latency_ms` parses as `u32`. Return `Ok(LogEntry)` or `Err(String)` on any violation.
2. **`is_error_entry(entry: &LogEntry) -> bool`**: Return `true` if `entry.level == "ERROR"` OR `entry.status >= 500`; otherwise `false`.
3. **`filter_valid_logs(lines: &[&str]) -> (Vec<LogEntry>, usize)`**: Skip blank or whitespace-only lines (counted as neither valid nor invalid). For each non-blank line, call `parse_log_line(line)`: push `Ok(entry)` into `entries` in order, or increment `invalid_count` on `Err(_)`. Return `(entries, invalid_count)`.

## Scope & Boundaries
- Rust 2021 standard library only (`std`), zero external crates, zero `unsafe`, zero `unwrap()`/`expect()`.
- Shared struct `LogEntry` (`#[derive(Debug, Clone, PartialEq, Eq)]`) with `pub timestamp: String`, `pub level: String`, `pub service: String`, `pub status: u16`, `pub latency_ms: u32`.
- Zero disk/network I/O.
