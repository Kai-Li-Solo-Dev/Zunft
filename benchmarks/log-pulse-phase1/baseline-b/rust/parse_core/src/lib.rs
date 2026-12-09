//! `parse_core`: pure parsing/validation of pipe-delimited log lines into `LogEntry`.
//!
//! Line format: `timestamp|level|service|status|latency_ms`
//! No I/O happens in this module; see `main.rs` for the stdin/stdout adapter.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LogEntry {
    pub timestamp: String,
    pub level: String,
    pub service: String,
    pub status: u16,
    pub latency_ms: u32,
}

/// Allowed `level` values (case-sensitive).
pub const LEVELS: [&str; 4] = ["DEBUG", "INFO", "WARN", "ERROR"];

const FIELD_COUNT: usize = 5;
const TIMESTAMP_LEN: usize = 20;
const STATUS_MIN: u16 = 100;
const STATUS_MAX: u16 = 599;

/// Parses one `timestamp|level|service|status|latency_ms` line.
///
/// Each field is trimmed of surrounding whitespace, then validated against the
/// shared `LogEntry` contract. Any violation yields `Err(message)`.
pub fn parse_log_line(line: &str) -> Result<LogEntry, String> {
    let fields: Vec<&str> = line.split('|').map(str::trim).collect();
    if fields.len() != FIELD_COUNT {
        return Err(format!(
            "expected exactly {FIELD_COUNT} '|'-separated fields, got {}",
            fields.len()
        ));
    }

    let timestamp = validate_timestamp(fields[0])?;
    let level = validate_level(fields[1])?;
    let service = validate_service(fields[2])?;
    let status = validate_status(fields[3])?;
    let latency_ms = validate_latency(fields[4])?;

    Ok(LogEntry {
        timestamp: timestamp.to_string(),
        level: level.to_string(),
        service: service.to_string(),
        status,
        latency_ms,
    })
}

/// An entry is an error if its level is `ERROR` or its HTTP status is 5xx.
pub fn is_error_entry(entry: &LogEntry) -> bool {
    entry.level == "ERROR" || entry.status >= 500
}

/// Parses many lines, skipping blank/whitespace-only ones.
///
/// Returns the valid entries (in input order) and the number of non-blank
/// lines that failed to parse.
pub fn filter_valid_logs(lines: &[&str]) -> (Vec<LogEntry>, usize) {
    let mut entries = Vec::new();
    let mut invalid_count = 0usize;
    for line in lines.iter().filter(|l| !l.trim().is_empty()) {
        match parse_log_line(line) {
            Ok(entry) => entries.push(entry),
            Err(_) => invalid_count += 1,
        }
    }
    (entries, invalid_count)
}

// ---------------------------------------------------------------------------
// Field validators (private)
// ---------------------------------------------------------------------------

/// Strict `YYYY-MM-DDTHH:MM:SSZ` (20 ASCII chars) with per-component ranges.
/// Note: day is range-checked `01..=31` only (no per-month calendar check), as
/// specified by the contract.
fn validate_timestamp(s: &str) -> Result<&str, String> {
    let b = s.as_bytes();
    let shape_ok = b.len() == TIMESTAMP_LEN
        && b[4] == b'-'
        && b[7] == b'-'
        && b[10] == b'T'
        && b[13] == b':'
        && b[16] == b':'
        && b[19] == b'Z'
        && [0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18]
            .iter()
            .all(|&i| b[i].is_ascii_digit());
    if !shape_ok {
        return Err(format!("invalid timestamp {s:?}: expected YYYY-MM-DDTHH:MM:SSZ"));
    }

    let two = |i: usize| u32::from(b[i] - b'0') * 10 + u32::from(b[i + 1] - b'0');
    let checks = [
        ("month", two(5), 1, 12),
        ("day", two(8), 1, 31),
        ("hour", two(11), 0, 23),
        ("minute", two(14), 0, 59),
        ("second", two(17), 0, 59),
    ];
    for (name, value, lo, hi) in checks {
        if value < lo || value > hi {
            return Err(format!("invalid timestamp {s:?}: {name} {value} out of range {lo}..={hi}"));
        }
    }
    Ok(s)
}

fn validate_level(s: &str) -> Result<&str, String> {
    if LEVELS.contains(&s) {
        Ok(s)
    } else {
        Err(format!("invalid level {s:?}: expected one of {LEVELS:?}"))
    }
}

fn validate_service(s: &str) -> Result<&str, String> {
    if s.is_empty() {
        return Err("invalid service: must be non-empty".to_string());
    }
    if s.chars().any(char::is_whitespace) {
        return Err(format!("invalid service {s:?}: must not contain whitespace"));
    }
    Ok(s)
}

/// Parses a non-empty run of ASCII digits only (rejects signs like `+5`/`-5`,
/// decimals, and anything `str::parse` would otherwise tolerate).
fn parse_digits<T: std::str::FromStr>(s: &str, field: &str) -> Result<T, String> {
    if s.is_empty() || !s.bytes().all(|c| c.is_ascii_digit()) {
        return Err(format!("invalid {field} {s:?}: expected a non-negative integer"));
    }
    s.parse::<T>()
        .map_err(|_| format!("invalid {field} {s:?}: integer out of range"))
}

fn validate_status(s: &str) -> Result<u16, String> {
    let status: u16 = parse_digits(s, "status")?;
    if (STATUS_MIN..=STATUS_MAX).contains(&status) {
        Ok(status)
    } else {
        Err(format!("invalid status {status}: expected {STATUS_MIN}..={STATUS_MAX}"))
    }
}

fn validate_latency(s: &str) -> Result<u32, String> {
    parse_digits(s, "latency_ms")
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;

    const GOOD: &str = "2024-03-01T12:00:00Z|INFO|api|200|120";

    fn entry(level: &str, status: u16) -> LogEntry {
        LogEntry {
            timestamp: "2024-03-01T12:00:00Z".into(),
            level: level.into(),
            service: "api".into(),
            status,
            latency_ms: 1,
        }
    }

    // --- parse_log_line: happy paths -----------------------------------------

    #[test]
    fn parses_valid_line() {
        assert_eq!(
            parse_log_line(GOOD),
            Ok(LogEntry {
                timestamp: "2024-03-01T12:00:00Z".into(),
                level: "INFO".into(),
                service: "api".into(),
                status: 200,
                latency_ms: 120,
            })
        );
    }

    #[test]
    fn trims_whitespace_around_fields() {
        let e = parse_log_line("  2024-03-01T12:00:00Z | WARN |\tauth\t| 404 | 0  ").unwrap();
        assert_eq!(e.level, "WARN");
        assert_eq!(e.service, "auth");
        assert_eq!(e.status, 404);
        assert_eq!(e.latency_ms, 0);
    }

    #[test]
    fn accepts_all_levels_and_boundaries() {
        for lvl in LEVELS {
            assert!(parse_log_line(&format!("2024-12-31T23:59:59Z|{lvl}|s|100|0")).is_ok());
        }
        assert_eq!(parse_log_line("2024-01-01T00:00:00Z|INFO|s|599|4294967295").unwrap().latency_ms, u32::MAX);
    }

    // --- parse_log_line: field count -----------------------------------------

    #[test]
    fn rejects_wrong_field_count() {
        assert!(parse_log_line("2024-03-01T12:00:00Z|INFO|api|200").is_err());
        assert!(parse_log_line("2024-03-01T12:00:00Z|INFO|api|200|120|x").is_err());
        assert!(parse_log_line("2024-03-01T12:00:00Z|INFO|api|200|120|").is_err());
        assert!(parse_log_line("").is_err());
    }

    // --- timestamp ----------------------------------------------------------

    #[test]
    fn rejects_bad_timestamps() {
        let bad = [
            "2024-03-01 12:00:00Z",   // space instead of T
            "2024-03-01T12:00:00",    // missing Z
            "2024-03-01T12:00:00z",   // lowercase z
            "2024-03-01T12:00:00.0Z", // fractional seconds
            "2024-3-01T12:00:00Z",    // short month
            "2024-00-01T12:00:00Z",   // month 0
            "2024-13-01T12:00:00Z",   // month 13
            "2024-03-00T12:00:00Z",   // day 0
            "2024-03-32T12:00:00Z",   // day 32
            "2024-03-01T24:00:00Z",   // hour 24
            "2024-03-01T12:60:00Z",   // minute 60
            "2024-03-01T12:00:60Z",   // second 60
            "2024-03-01T12:00:00+00:00",
            "２024-03-01T12:00:00Z",  // non-ASCII digit
            "",
        ];
        for ts in bad {
            assert!(parse_log_line(&format!("{ts}|INFO|api|200|1")).is_err(), "accepted {ts:?}");
        }
    }

    // --- level --------------------------------------------------------------

    #[test]
    fn rejects_bad_levels() {
        for lvl in ["info", "Info", "TRACE", "WARNING", "FATAL", ""] {
            assert!(parse_log_line(&format!("2024-03-01T12:00:00Z|{lvl}|api|200|1")).is_err(), "accepted {lvl:?}");
        }
    }

    // --- service ------------------------------------------------------------

    #[test]
    fn rejects_bad_services() {
        for svc in ["", "   ", "my api", "a\tb"] {
            assert!(parse_log_line(&format!("2024-03-01T12:00:00Z|INFO|{svc}|200|1")).is_err(), "accepted {svc:?}");
        }
    }

    // --- status -------------------------------------------------------------

    #[test]
    fn rejects_bad_status() {
        for st in ["99", "600", "0", "-200", "+200", "200.0", "abc", "", "70000", "2 00"] {
            assert!(parse_log_line(&format!("2024-03-01T12:00:00Z|INFO|api|{st}|1")).is_err(), "accepted {st:?}");
        }
    }

    // --- latency ------------------------------------------------------------

    #[test]
    fn rejects_bad_latency() {
        for lat in ["-1", "+1", "1.5", "abc", "", "4294967296", "1e3"] {
            assert!(parse_log_line(&format!("2024-03-01T12:00:00Z|INFO|api|200|{lat}")).is_err(), "accepted {lat:?}");
        }
    }

    // --- is_error_entry -----------------------------------------------------

    #[test]
    fn error_classification() {
        assert!(is_error_entry(&entry("ERROR", 200)));
        assert!(is_error_entry(&entry("INFO", 500)));
        assert!(is_error_entry(&entry("DEBUG", 599)));
        assert!(!is_error_entry(&entry("WARN", 499)));
        assert!(!is_error_entry(&entry("INFO", 404)));
    }

    // --- filter_valid_logs --------------------------------------------------

    #[test]
    fn filters_and_counts() {
        let lines = [
            GOOD,
            "",
            "   \t ",
            "garbage",
            "2024-03-01T12:00:01Z|ERROR|db|503|900",
            "2024-03-01T12:00:02Z|info|db|200|5",
        ];
        let (entries, invalid) = filter_valid_logs(&lines);
        assert_eq!(invalid, 2);
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0].service, "api");
        assert_eq!(entries[1].service, "db");
    }

    #[test]
    fn filter_empty_input() {
        assert_eq!(filter_valid_logs(&[]), (vec![], 0));
        assert_eq!(filter_valid_logs(&["", "  "]), (vec![], 0));
    }
}
