//! md_core — shared type definitions.
//!
//! The three public functions (`escape_html`, `render_inline`,
//! `render_markdown`) all operate directly on `&str` and return `String`.
//! No shared structs, enums, or traits are required for this unit.

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct WikiLink {
    pub target: String,
    pub normalized: String,
    pub display: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct NoteMeta {
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}

pub fn normalize_note_key(raw: &str) -> String {
    let mut t = raw.trim();
    let lower_t = t.to_lowercase();
    if lower_t.ends_with(".md") {
        t = &t[..t.len() - 3];
    }
    let collapsed = t.split_whitespace().collect::<Vec<_>>().join(" ");
    collapsed.to_lowercase()
}

pub fn extract_links_and_tags(source: &str) -> NoteMeta {
    let (mut in_fence, mut kept) = (false, Vec::new());
    for l in source.lines() {
        if l.trim_start().starts_with("```") {
            in_fence = !in_fence;
        } else if !in_fence {
            kept.push(l);
        }
    }
    let plain = kept.join("\n").split('`').step_by(2).collect::<Vec<_>>().join("~");
    let mut links = Vec::new();
    for p in plain.split("[[").skip(1) {
        if let Some((inner, _)) = p.split_once("]]") {
            let (t, d) = inner.split_once('|').unwrap_or((inner, inner));
            let target = t.trim().to_string();
            if !target.is_empty() {
                links.push(WikiLink {
                    normalized: normalize_note_key(&target),
                    target,
                    display: d.trim().to_string(),
                });
            }
        }
    }
    let tags = plain
        .split_whitespace()
        .filter_map(|w| w.strip_prefix('#'))
        .filter_map(|r| {
            let t: String = r
                .chars()
                .take_while(|c| c.is_ascii_alphanumeric() || "_-/".contains(*c))
                .collect();
            (!t.is_empty()).then_some(t.to_ascii_lowercase())
        })
        .collect::<std::collections::BTreeSet<_>>()
        .into_iter()
        .collect();
    NoteMeta { links, tags }
}

pub fn rewrite_renamed_links(source: &str, old_title: &str, new_title: &str) -> String {
    let (ok, mut f) = (normalize_note_key(old_title), false);
    let rw = |c: &str| {
        let head = c.split("[[").next().unwrap_or("").to_string();
        c.split("[[").skip(1).fold(head, |a, seg| {
            let Some((inn, tail)) = seg.split_once("]]") else { return format!("{a}[[{seg}"); };
            let (t, al) = inn.split_once('|').map_or((inn, None), |(t, x)| (t, Some(x)));
            let r = match (normalize_note_key(t.trim()) == ok, al) {
                (false, _) => format!("[[{inn}]]"),
                (true, None) => format!("[[{new_title}]]"),
                (true, Some(x)) => format!("[[{new_title}|{x}]]"),
            };
            format!("{a}{r}{tail}")
        })
    };
    source.split_inclusive('\n').map(|l| {
        if l.trim_start().starts_with("```") { f = !f; return l.into(); }
        if f { return l.into(); }
        l.split('`').enumerate().map(|(i, c)| if i % 2 == 1 { c.into() } else { rw(c) }).collect::<Vec<_>>().join("`")
    }).collect()
}
