pub fn normalize_note_key(raw: &str) -> String {
    let mut t = raw.trim();
    let lower_t = t.to_lowercase();
    if lower_t.ends_with(".md") {
        t = &t[..t.len() - 3];
    }
    let collapsed = t.split_whitespace().collect::<Vec<_>>().join(" ");
    collapsed.to_lowercase()
}
