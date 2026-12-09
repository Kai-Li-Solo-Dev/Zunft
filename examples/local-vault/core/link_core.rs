

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiLink {
    pub target: String,
    pub normalized: String,
    pub display: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NoteMeta {
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}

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

pub fn extract_links_and_tags(source: &str) -> NoteMeta {
    let (mut in_fence, mut kept) = (false, Vec::new());
    for l in source.lines() {
        if l.trim_start().starts_with("```") { in_fence = !in_fence; } else if !in_fence { kept.push(l); }
    }
    let plain = kept.join("\n").split('`').step_by(2).collect::<Vec<_>>().join(" ");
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

pub fn rewrite_renamed_links(source: &str, old_title: &str, new_title: &str) -> String {
    let normalized_old = normalize_note_key(old_title);
    let mut in_fence = false;
    let rewrite_segment = |segment: &str| {
        let mut parts = segment.split("[[");
        let first = parts.next().unwrap_or("");
        parts.fold(first.to_string(), |acc, part| {
            let Some((inner, tail)) = part.split_once("]]") else {
                return format!("{acc}[[{part}");
            };
            let (target, alias) = inner.split_once('|').unwrap_or((inner, ""));
            let replacement = match (normalize_note_key(target) == normalized_old, alias) {
                (false, _) => format!("[[{inner}]]"),
                (true, "") => format!("[[{new_title}]]"),
                (true, alias) => format!("[[{new_title}|{alias}]]"),
            };
            format!("{acc}{replacement}{tail}")
        })
    };
    source
        .split_inclusive('\n')
        .map(|line| {
            if line.trim_start().starts_with("```") {
                in_fence = !in_fence;
                return line.to_string();
            }
            if in_fence {
                return line.to_string();
            }
            line.split('`')
                .enumerate()
                .map(|(index, segment)| {
                    if index % 2 == 1 {
                        segment.to_string()
                    } else {
                        rewrite_segment(segment)
                    }
                })
                .collect::<Vec<String>>()
                .join("`")
        })
        .collect()
}
