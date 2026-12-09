pub fn normalize_note_key(raw: &str) -> String {
    let trimmed = raw.trim();
    let bytes = trimmed.as_bytes();
    let without_ext = if bytes.len() >= 3 && bytes[bytes.len() - 3..].eq_ignore_ascii_case(b".md") {
        &trimmed[..trimmed.len() - 3]
    } else {
        trimmed
    };
    let mut result = String::with_capacity(without_ext.len());
    let mut prev_space = false;
    for c in without_ext.chars() {
        if c.is_whitespace() {
            if !prev_space && !result.is_empty() {
                result.push(' ');
                prev_space = true;
            }
        } else {
            result.push(c);
            prev_space = false;
        }
    }
    while result.ends_with(' ') {
        result.pop();
    }
    result.to_lowercase()
}
