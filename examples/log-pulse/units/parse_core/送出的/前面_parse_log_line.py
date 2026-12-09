pub fn is_error_entry(entry: &LogEntry) -> bool {
    entry.level == "ERROR" || entry.status >= 500
}
