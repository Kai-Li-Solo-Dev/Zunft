// Neutral conformance tests for Rust `parse_core`, written only from the log-pulse brief.
// The runner wraps the implementation as `mod parse_core { include!(...) }` and includes this file.
// Test names starting with `policy_` depend on an ambiguous reading of the brief and are reported separately.
#[cfg(test)]
mod conformance {
    use super::parse_core::*;

    fn ok(line: &str) -> LogEntry {
        parse_log_line(line).unwrap_or_else(|e| panic!("expected Ok for {line:?}, got Err({e})"))
    }
    fn err(line: &str) {
        assert!(parse_log_line(line).is_err(), "expected Err for {line:?}");
    }
    fn e(level: &str, status: u16) -> LogEntry {
        LogEntry { timestamp: "2026-12-10T04:40:00Z".into(), level: level.into(), service: "api".into(), status, latency_ms: 5 }
    }

    // ---- parse_log_line: happy path ----
    #[test]
    fn parses_valid_line() {
        let x = ok("2026-12-10T04:40:00Z|INFO|api|200|12");
        assert_eq!(x, LogEntry { timestamp: "2026-12-10T04:40:00Z".into(), level: "INFO".into(), service: "api".into(), status: 200, latency_ms: 12 });
    }
    #[test]
    fn trims_each_field() {
        let x = ok("  2026-12-10T04:40:00Z |  ERROR | billing-svc |  503 | 0  ");
        assert_eq!((x.level.as_str(), x.service.as_str(), x.status, x.latency_ms), ("ERROR", "billing-svc", 503, 0));
        assert_eq!(x.timestamp, "2026-12-10T04:40:00Z");
    }
    #[test]
    fn accepts_boundaries() {
        ok("2026-01-01T00:00:00Z|DEBUG|a|100|0");
        ok("2026-12-31T23:59:59Z|WARN|a|599|4294967295");
    }

    // ---- field count ----
    #[test] fn rejects_four_fields() { err("2026-12-10T04:40:00Z|INFO|api|200"); }
    #[test] fn rejects_six_fields() { err("2026-12-10T04:40:00Z|INFO|api|200|12|x"); }
    #[test] fn rejects_empty_line() { err(""); }

    // ---- timestamp ----
    #[test] fn rejects_lowercase_z() { err("2026-12-10T04:40:00z|INFO|api|200|12"); }
    #[test] fn rejects_space_separator() { err("2026-12-10 04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_millis() { err("2026-12-10T04:40:00.123Z|INFO|api|200|12"); }
    #[test] fn rejects_offset() { err("2026-12-10T04:40:00+08:00|INFO|api|200|12"); }
    #[test] fn rejects_month_13() { err("2026-13-10T04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_month_00() { err("2026-00-10T04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_day_32() { err("2026-12-32T04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_day_00() { err("2026-12-00T04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_hour_24() { err("2026-12-10T24:00:00Z|INFO|api|200|12"); }
    #[test] fn rejects_minute_60() { err("2026-12-10T04:60:00Z|INFO|api|200|12"); }
    #[test] fn rejects_second_60() { err("2026-12-10T04:40:60Z|INFO|api|200|12"); }
    #[test] fn rejects_non_digit() { err("2026-1a-10T04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_short_date() { err("2026-1-10T04:40:00Z|INFO|api|200|12"); }
    #[test] fn rejects_non_ascii_digit() { err("2026-１2-10T04:40:00Z|INFO|api|200|12"); }
    #[test]
    fn policy_feb_30_follows_range_rule() {
        // Brief gives day range 01..=31 without calendar validity. Literal reading: accept.
        ok("2026-02-30T04:40:00Z|INFO|api|200|12");
    }

    // ---- level ----
    #[test] fn rejects_lowercase_level() { err("2026-12-10T04:40:00Z|info|api|200|12"); }
    #[test] fn rejects_unknown_level() { err("2026-12-10T04:40:00Z|FATAL|api|200|12"); }

    // ---- service ----
    #[test] fn rejects_empty_service() { err("2026-12-10T04:40:00Z|INFO||200|12"); }
    #[test] fn rejects_blank_service() { err("2026-12-10T04:40:00Z|INFO|   |200|12"); }
    #[test] fn rejects_inner_space_service() { err("2026-12-10T04:40:00Z|INFO|api gw|200|12"); }
    #[test] fn rejects_inner_tab_service() { err("2026-12-10T04:40:00Z|INFO|api\tgw|200|12"); }

    // ---- status ----
    #[test] fn rejects_status_99() { err("2026-12-10T04:40:00Z|INFO|api|99|12"); }
    #[test] fn rejects_status_600() { err("2026-12-10T04:40:00Z|INFO|api|600|12"); }
    #[test] fn rejects_status_text() { err("2026-12-10T04:40:00Z|INFO|api|OK|12"); }
    #[test] fn rejects_status_negative() { err("2026-12-10T04:40:00Z|INFO|api|-200|12"); }
    #[test] fn rejects_status_overflow() { err("2026-12-10T04:40:00Z|INFO|api|70000|12"); }
    #[test]
    fn policy_status_plus_sign_rejected() {
        // Rust's str::parse accepts "+200"; a strict reading of "integer" rejects it.
        err("2026-12-10T04:40:00Z|INFO|api|+200|12");
    }

    // ---- latency ----
    #[test] fn rejects_negative_latency() { err("2026-12-10T04:40:00Z|INFO|api|200|-1"); }
    #[test] fn rejects_float_latency() { err("2026-12-10T04:40:00Z|INFO|api|200|1.5"); }
    #[test] fn rejects_empty_latency() { err("2026-12-10T04:40:00Z|INFO|api|200|"); }
    #[test] fn rejects_latency_overflow_u32() { err("2026-12-10T04:40:00Z|INFO|api|200|4294967296"); }

    // ---- is_error_entry ----
    #[test] fn error_level_is_error() { assert!(is_error_entry(&e("ERROR", 200))); }
    #[test] fn status_500_is_error() { assert!(is_error_entry(&e("INFO", 500))); }
    #[test] fn status_599_is_error() { assert!(is_error_entry(&e("DEBUG", 599))); }
    #[test] fn status_499_warn_not_error() { assert!(!is_error_entry(&e("WARN", 499))); }
    #[test] fn info_200_not_error() { assert!(!is_error_entry(&e("INFO", 200))); }

    // ---- filter_valid_logs ----
    #[test]
    fn filter_keeps_order_counts_invalid_skips_blank() {
        let lines = [
            "2026-12-10T04:40:01Z|INFO|b|200|5",
            "",
            "   \t ",
            "garbage",
            "2026-12-10T04:40:02Z|ERROR|a|500|9",
            "2026-12-10T04:40:03Z|info|a|200|1",
        ];
        let (entries, invalid) = filter_valid_logs(&lines);
        assert_eq!(invalid, 2);
        assert_eq!(entries.iter().map(|x| x.service.as_str()).collect::<Vec<_>>(), vec!["b", "a"]);
        assert_eq!(entries[1].latency_ms, 9);
    }
    #[test]
    fn filter_empty_input() {
        let (entries, invalid) = filter_valid_logs(&[]);
        assert!(entries.is_empty());
        assert_eq!(invalid, 0);
    }
    #[test]
    fn filter_all_blank() {
        let (entries, invalid) = filter_valid_logs(&["", "  ", "\t"]);
        assert!(entries.is_empty());
        assert_eq!(invalid, 0);
    }
}
