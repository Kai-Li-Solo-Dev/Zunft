pub fn extract_links_and_tags(source: &str) -> NoteMeta {
    let (mut in_fence, mut kept) = (false, Vec::new());
    for l in source.lines() {
        if l.trim_start().starts_with("```") { in_fence = !in_fence; } else if !in_fence { kept.push(l); }
    }
    let plain = kept.join("\n").split('`').step_by(2).collect::<Vec<_>>().join("~");
    let mut links = Vec::new();
    for p in plain.split("[[").skip(1) {
        if let Some((inner, _)) = p.split_once("]]") {
            let (t, d) = inner.split_once('|').unwrap_or((inner, inner));
            let target = t.trim().to_string();
            if !target.is_empty() { links.push(WikiLink { normalized: normalize_note_key(&target), target, display: d.trim().to_string() }); }
        }
    }
    let tags = plain.split_whitespace().filter_map(|w| w.strip_prefix('#')).filter_map(|r| {
        let t: String = r.chars().take_while(|c| c.is_ascii_alphanumeric() || "_-/".contains(*c)).collect();
        (!t.is_empty()).then_some(t.to_ascii_lowercase())
    }).collect::<std::collections::BTreeSet<_>>().into_iter().collect();
    NoteMeta { links, tags }
}
