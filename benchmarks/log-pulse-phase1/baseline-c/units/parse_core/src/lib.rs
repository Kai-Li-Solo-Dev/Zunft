//! `parse_core`: pure, std-only parser for pipe-delimited log lines.
//!
//! Line format: `timestamp|level|service|status|latency_ms`.
//! No disk or network I/O happens in this module; invalid input fails closed
//! with `Err(message)`.

/// One validated log record (see "LogEntry" in the product brief).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LogEntry {
    pub timestamp: String,
    pub level: String,
    pub service: String,
    pub status: u16,
    pub latency_ms: u32,
}

/// Allowed values for `LogEntry::level` (case-sensitive).
pub const LEVELS: [&str; 4] = ["DEBUG", "INFO", "WARN", "ERROR"];

const FIELD_COUNT: usize = 5;

/// Parses and validates one `timestamp|level|service|status|latency_ms` line.
pub fn parse_log_line(line: &str) -> Result<LogEntry, String> {
    let fields: Vec<&str> = line.split('|').map(str::trim).collect();
    if fields.len() != FIELD_COUNT {
        return Err(format!(
            "expected {} '|'-separated fields, got {}",
            FIELD_COUNT,
            fields.len()
        ));
    }
    Ok(LogEntry {
        timestamp: validate_timestamp(fields[0])?.to_string(),
        level: validate_level(fields[1])?.to_string(),
        service: validate_service(fields[2])?.to_string(),
        status: parse_status(fields[3])?,
        latency_ms: parse_latency(fields[4])?,
    })
}

/// An entry is an error when its level is `ERROR` or its status is 5xx.
pub fn is_error_entry(entry: &LogEntry) -> bool {
    entry.level == "ERROR" || entry.status >= 500
}

/// Parses every non-blank line; returns valid entries (in order) and the
/// number of invalid lines. Blank / whitespace-only lines are ignored.
pub fn filter_valid_logs(lines: &[&str]) -> (Vec<LogEntry>, usize) {
    let mut entries = Vec::new();
    let mut invalid_count = 0;
    for line in lines.iter().filter(|l| !l.trim().is_empty()) {
        match parse_log_line(line) {
            Ok(entry) => entries.push(entry),
            Err(_) => invalid_count += 1,
        }
    }
    (entries, invalid_count)
}

/// Strict 20-char `YYYY-MM-DDTHH:MM:SSZ`; each component is range-checked
/// independently exactly as the brief specifies (no calendar check, so e.g.
/// `02-31` passes the `01..=31` day range).
fn validate_timestamp(ts: &str) -> Result<&str, String> {
    let b = ts.as_bytes();
    let shape_ok = b.len() == 20
        && b[4] == b'-'
        && b[7] == b'-'
        && b[10] == b'T'
        && b[13] == b':'
        && b[16] == b':'
        && b[19] == b'Z';
    if !shape_ok {
        return Err(format!("invalid timestamp format: {ts:?}"));
    }
    // (start, end, min, max) for month, day, hour, minute, second; year is digits only.
    let ranges = [(5, 7, 1, 12), (8, 10, 1, 31), (11, 13, 0, 23), (14, 16, 0, 59), (17, 19, 0, 59)];
    digits_value(&ts[0..4]).ok_or_else(|| format!("invalid timestamp year: {ts:?}"))?;
    for (start, end, min, max) in ranges {
        match digits_value(&ts[start..end]) {
            Some(v) if (min..=max).contains(&v) => {}
            _ => return Err(format!("timestamp component out of range: {ts:?}")),
        }
    }
    Ok(ts)
}

fn validate_level(level: &str) -> Result<&str, String> {
    if LEVELS.contains(&level) {
        Ok(level)
    } else {
        Err(format!("invalid level: {level:?}"))
    }
}

/// Service must be non-empty and contain no whitespace (already trimmed).
fn validate_service(service: &str) -> Result<&str, String> {
    if service.is_empty() || service.chars().any(char::is_whitespace) {
        Err(format!("invalid service: {service:?}"))
    } else {
        Ok(service)
    }
}

fn parse_status(raw: &str) -> Result<u16, String> {
    match digits_value(raw) {
        Some(v) if (100..=599).contains(&v) => Ok(v as u16),
        _ => Err(format!("invalid status (expected integer 100..=599): {raw:?}")),
    }
}

fn parse_latency(raw: &str) -> Result<u32, String> {
    digits_value(raw)
        .and_then(|v| u32::try_from(v).ok())
        .ok_or_else(|| format!("invalid latency_ms (expected integer >= 0): {raw:?}"))
}

/// Parses a string made only of ASCII digits (no sign, no spaces).
fn digits_value(s: &str) -> Option<u64> {
    if s.is_empty() || !s.bytes().all(|c| c.is_ascii_digit()) {
        return None;
    }
    s.parse::<u64>().ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn entry(level: &str, status: u16) -> LogEntry {
        LogEntry {
            timestamp: "2026-04-10T12:00:00Z".into(),
            level: level.into(),
            service: "auth".into(),
            status,
            latency_ms: 10,
        }
    }

    #[test]
    fn parses_seam_dry_run_line() {
        let e = parse_log_line("2026-04-10T12:00:00Z|ERROR|auth|503|1200").unwrap();
        assert_eq!(
            e,
            LogEntry {
                timestamp: "2026-04-10T12:00:00Z".into(),
                level: "ERROR".into(),
                service: "auth".into(),
                status: 503,
                latency_ms: 1200,
            }
        );
        assert!(is_error_entry(&e));
    }

    #[test]
    fn trims_whitespace_around_fields() {
        let e = parse_log_line("  2026-01-01T00:00:00Z | INFO |  api | 200 | 0  ").unwrap();
        assert_eq!(e.service, "api");
        assert_eq!(e.level, "INFO");
        assert_eq!(e.status, 200);
        assert_eq!(e.latency_ms, 0);
    }

    #[test]
    fn rejects_wrong_field_count() {
        assert!(parse_log_line("2026-04-10T12:00:00Z|ERROR|auth|503").is_err());
        assert!(parse_log_line("2026-04-10T12:00:00Z|ERROR|auth|503|1|2").is_err());
        assert!(parse_log_line("").is_err());
    }

    #[test]
    fn rejects_bad_timestamps() {
        let bad = [
            "2026-04-10 12:00:00Z",
            "2026-04-10T12:00:00",
            "2026-04-10T12:00:00.000Z",
            "2026-13-10T12:00:00Z",
            "2026-00-10T12:00:00Z",
            "2026-04-00T12:00:00Z",
            "2026-04-32T12:00:00Z",
            "2026-04-10T24:00:00Z",
            "2026-04-10T12:60:00Z",
            "2026-04-10T12:00:60Z",
            "20x6-04-10T12:00:00Z",
            "2026-04-10T1a:00:00Z",
            "2026-04-10t12:00:00z",
        ];
        for ts in bad {
            let line = format!("{ts}|INFO|auth|200|1");
            assert!(parse_log_line(&line).is_err(), "should reject {ts}");
        }
    }

    #[test]
    fn rejects_non_ascii_without_panicking() {
        assert!(parse_log_line("2026-04-1\u{e9}12:00:00Z|INFO|a|200|1").is_err());
        assert!(parse_log_line("\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}\u{e9}|INFO|a|200|1").is_err());
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|a|\u{663}\u{663}\u{663}|1").is_err());
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|caf\u{e9}|200|1").is_ok());
    }

    #[test]
    fn accepts_timestamp_boundaries() {
        for ts in ["0000-01-01T00:00:00Z", "9999-12-31T23:59:59Z"] {
            assert!(parse_log_line(&format!("{ts}|INFO|a|200|1")).is_ok());
        }
    }

    #[test]
    fn level_is_case_sensitive_and_closed() {
        for lvl in LEVELS {
            assert!(parse_log_line(&format!("2026-04-10T12:00:00Z|{lvl}|a|200|1")).is_ok());
        }
        for lvl in ["error", "Info", "TRACE", "WARNING", ""] {
            assert!(parse_log_line(&format!("2026-04-10T12:00:00Z|{lvl}|a|200|1")).is_err());
        }
    }

    #[test]
    fn rejects_bad_service() {
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO||200|1").is_err());
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|   |200|1").is_err());
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|my svc|200|1").is_err());
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|my\tsvc|200|1").is_err());
    }

    #[test]
    fn status_range_and_format() {
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|a|100|1").is_ok());
        assert!(parse_log_line("2026-04-10T12:00:00Z|INFO|a|599|1").is_ok());
        for s in ["99", "600", "-200", "+200", "20.0", "abc", "", "99999999999999999999999"] {
            let line = format!("2026-04-10T12:00:00Z|INFO|a|{s}|1");
            assert!(parse_log_line(&line).is_err(), "should reject status {s:?}");
        }
    }

    #[test]
    fn latency_format() {
        let max = parse_log_line("2026-04-10T12:00:00Z|INFO|a|200|4294967295").unwrap();
        assert_eq!(max.latency_ms, u32::MAX);
        for s in ["-1", "+1", "1.5", "4294967296", "", "1e3"] {
            let line = format!("2026-04-10T12:00:00Z|INFO|a|200|{s}");
            assert!(parse_log_line(&line).is_err(), "should reject latency {s:?}");
        }
    }

    #[test]
    fn error_classification() {
        assert!(is_error_entry(&entry("ERROR", 200)));
        assert!(is_error_entry(&entry("INFO", 500)));
        assert!(is_error_entry(&entry("DEBUG", 599)));
        assert!(!is_error_entry(&entry("WARN", 499)));
        assert!(!is_error_entry(&entry("INFO", 200)));
    }

    #[test]
    fn filter_skips_blanks_and_counts_invalid() {
        let lines = [
            "2026-04-10T12:00:00Z|ERROR|auth|503|1200",
            "",
            "   \t ",
            "garbage",
            "2026-04-10T12:00:01Z|INFO|api|200|15",
            "2026-04-10T12:00:02Z|info|api|200|15",
        ];
        let (entries, invalid) = filter_valid_logs(&lines);
        assert_eq!(invalid, 2);
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].service, "auth");
        assert_eq!(entries[1].service, "api");
    }

    #[test]
    fn filter_seam_and_empty() {
        let (entries, invalid) = filter_valid_logs(&["2026-04-10T12:00:00Z|ERROR|auth|503|1200"]);
        assert_eq!((entries.len(), invalid), (1, 0));
        assert_eq!(filter_valid_logs(&[]), (vec![], 0));
    }
}
