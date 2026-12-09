pub fn parse_log_line(line: &str) -> Result<LogEntry, String> {
    let err = || "invalid log line".to_string();
    let parts: Vec<&str> = line.split('|').collect();
    if parts.len() != 5 {
        return Err(err());
    }
    let timestamp = parts[0].trim();
    let level = parts[1].trim();
    let service = parts[2].trim();
    let status_str = parts[3].trim();
    let latency_str = parts[4].trim();

    if !timestamp.is_ascii() {
        return Err(err());
    }
    let tb = timestamp.as_bytes();
    if tb.len() != 20
        || tb[4] != b'-'
        || tb[7] != b'-'
        || tb[10] != b'T'
        || tb[13] != b':'
        || tb[16] != b':'
        || tb[19] != b'Z'
    {
        return Err(err());
    }
    if !tb[0..4].iter().all(|b| b.is_ascii_digit())
        || !tb[5..7].iter().all(|b| b.is_ascii_digit())
        || !tb[8..10].iter().all(|b| b.is_ascii_digit())
        || !tb[11..13].iter().all(|b| b.is_ascii_digit())
        || !tb[14..16].iter().all(|b| b.is_ascii_digit())
        || !tb[17..19].iter().all(|b| b.is_ascii_digit())
    {
        return Err(err());
    }
    let month: u32 = match timestamp[5..7].parse() { Ok(v) => v, Err(_) => return Err(err()) };
    let day: u32 = match timestamp[8..10].parse() { Ok(v) => v, Err(_) => return Err(err()) };
    let hour: u32 = match timestamp[11..13].parse() { Ok(v) => v, Err(_) => return Err(err()) };
    let minute: u32 = match timestamp[14..16].parse() { Ok(v) => v, Err(_) => return Err(err()) };
    let second: u32 = match timestamp[17..19].parse() { Ok(v) => v, Err(_) => return Err(err()) };
    if !(1..=12).contains(&month)
        || !(1..=31).contains(&day)
        || hour > 23
        || minute > 59
        || second > 59
    {
        return Err(err());
    }

    if !matches!(level, "DEBUG" | "INFO" | "WARN" | "ERROR") {
        return Err(err());
    }
    if service.is_empty() || service.chars().any(|c| c.is_whitespace()) {
        return Err(err());
    }
    let status: u16 = match status_str.parse() { Ok(v) => v, Err(_) => return Err(err()) };
    if !(100..=599).contains(&status) {
        return Err(err());
    }
    let latency_ms: u32 = match latency_str.parse() { Ok(v) => v, Err(_) => return Err(err()) };

    Ok(LogEntry {
        timestamp: timestamp.to_string(),
        level: level.to_string(),
        service: service.to_string(),
        status,
        latency_ms,
    })
}
