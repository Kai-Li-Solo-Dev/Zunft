#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LogEntry {
    pub timestamp: String,
    pub level: String,
    pub service: String,
    pub status: u16,
    pub latency_ms: u32,
}

pub fn parse_log_line(line: &str) -> Result<LogEntry, String> {
    let err = || "invalid log line".to_string();
    let parts: Vec<&str> = line.split('|').map(str::trim).collect();
    if parts.len() != 5 {
        return Err(err());
    }
    let (ts, lvl, svc) = (parts[0], parts[1], parts[2]);
    let b = ts.as_bytes();
    let seps = [(4, b'-'), (7, b'-'), (10, b'T'), (13, b':'), (16, b':'), (19, b'Z')];
    if b.len() != 20 || !seps.iter().all(|&(i, c)| b[i] == c) {
        return Err(err());
    }
    let bounds = [(0..4, 0u16, 9999), (5..7, 1, 12), (8..10, 1, 31), (11..13, 0, 23), (14..16, 0, 59), (17..19, 0, 59)];
    let ts_ok = bounds.iter().all(|(r, lo, hi)| ts[r.clone()].parse::<u16>().map_or(false, |v| v >= *lo && v <= *hi));
    let status: u16 = parts[3].parse().map_err(|_| err())?;
    let latency_ms: u32 = parts[4].parse().map_err(|_| err())?;
    let valid = [
        ts_ok,
        matches!(lvl, "DEBUG" | "INFO" | "WARN" | "ERROR"),
        !svc.is_empty(),
        !svc.chars().any(char::is_whitespace),
        (100..=599).contains(&status),
    ];
    if !valid.iter().all(|&x| x) {
        return Err(err());
    }
    Ok(LogEntry {
        timestamp: ts.to_string(),
        level: lvl.to_string(),
        service: svc.to_string(),
        status,
        latency_ms,
    })
}

pub fn is_error_entry(entry: &LogEntry) -> bool {
    entry.level == "ERROR" || entry.status >= 500
}

pub fn filter_valid_logs(lines: &[&str]) -> (Vec<LogEntry>, usize) {
    let mut entries = Vec::new();
    let mut invalid_count = 0usize;
    for &line in lines {
        if line.trim().is_empty() {
            continue;
        }
        match parse_log_line(line) {
            Ok(e) => entries.push(e),
            Err(_) => invalid_count += 1,
        }
    }
    (entries, invalid_count)
}
