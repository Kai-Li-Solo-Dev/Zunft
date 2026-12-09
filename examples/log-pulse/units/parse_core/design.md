### parse_log_line
- 拿到：`line: &str`
- 交出：`Result<LogEntry, String>`
- 要做的事：Split `line` on `|` into exactly 5 fields and trim each field; validate `timestamp` has length 20 with bytes `-` at 4 and 7, `T` at 10, `:` at 13 and 16, `Z` at 19, and valid numeric slices year (4 digits), month `1..=12`, day `1..=31`, hour `0..=23`, minute `0..=59`, second `0..=59`; validate `level` is one of `"DEBUG"`, `"INFO"`, `"WARN"`, `"ERROR"`; validate `service` is non-empty and contains no whitespace; parse `status` as `u16` in `100..=599`; parse `latency_ms` as `u32`; return `Ok(LogEntry { timestamp, level, service, status, latency_ms })` on success, or `Err("invalid log line".to_string())` on ANY invalid input.
- 例子：
  - `"2026-04-10T12:00:00Z|ERROR|auth|503|1200"` -> `Ok(LogEntry { timestamp: "2026-04-10T12:00:00Z".to_string(), level: "ERROR".to_string(), service: "auth".to_string(), status: 503, latency_ms: 1200 })`
  - `"2026-04-10T12:00:00Z|ERROR|auth|999|1200"` -> `Err("invalid log line".to_string())`
- compare：路數 7、巢狀 1、行數 28（勝出：B）

### is_error_entry
- 拿到：`entry: &LogEntry`
- 交出：`bool`
- 要做的事：Return `true` if `entry.level == "ERROR"` OR `entry.status >= 500`; otherwise `false`.
- 例子：
  - `&LogEntry { timestamp: "2026-04-10T12:00:00Z".to_string(), level: "ERROR".to_string(), service: "auth".to_string(), status: 200, latency_ms: 10 }` -> `true`
  - `&LogEntry { timestamp: "2026-04-10T12:00:00Z".to_string(), level: "INFO".to_string(), service: "auth".to_string(), status: 200, latency_ms: 10 }` -> `false`
  - `&LogEntry { timestamp: "2026-04-10T12:00:00Z".to_string(), level: "WARN".to_string(), service: "auth".to_string(), status: 503, latency_ms: 10 }` -> `true`

### filter_valid_logs
- 拿到：`lines: &[&str]`
- 交出：`(Vec<LogEntry>, usize)`
- 要做的事：Initialize `entries = Vec::new()` and `invalid_count = 0usize`; for each `&line` in `lines`, skip if `line.trim().is_empty()`; otherwise call `parse_log_line(line)`: on `Ok(e)` push `e` to `entries`, on `Err(_)` increment `invalid_count`; return `(entries, invalid_count)`.
- 例子：
  - `&["2026-04-10T12:00:00Z|INFO|auth|200|10", "   ", "bad"]` -> `(vec![LogEntry { timestamp: "2026-04-10T12:00:00Z".to_string(), level: "INFO".to_string(), service: "auth".to_string(), status: 200, latency_ms: 10 }], 1usize)`

## Requirement Coverage
- 1: parse_log_line
- 2: is_error_entry
- 3: filter_valid_logs
