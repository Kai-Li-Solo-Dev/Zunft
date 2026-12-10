pub fn normalize_note_key(raw: &str) -> String {
    let mut t = raw.trim();
    let lower_t = t.to_lowercase();
    if lower_t.ends_with(".md") {
        t = &t[..t.len() - 3];
    }
    let collapsed = t.split_whitespace().collect::<Vec<_>>().join(" ");
    collapsed.to_lowercase()
}


pub fn rewrite_renamed_links(source: &str, old_title: &str, new_title: &str) -> String {
    let old_norm = normalize_note_key(old_title);
    let rw = |part: &str| -> String {
        let mut res = String::new();
        let mut rest = part;
        loop {
            let Some(start) = rest.find("[[") else {
                res.push_str(rest);
                break;
            };
            res.push_str(&rest[..start]);
            let after = &rest[start + 2..];
            let Some(end) = after.find("]]") else {
                res.push_str(&rest[start..]);
                break;
            };
            let content = &after[..end];
            let (target_part, alias_part) = match content.split_once('|') {
                Some((t, a)) => (t, Some(a)),
                None => (content, None),
            };
            if normalize_note_key(target_part.trim()) == old_norm {
                res.push_str("[[");
                res.push_str(new_title);
                if let Some(a) = alias_part {
                    res.push('|');
                    res.push_str(a);
                }
                res.push_str("]]");
            } else {
                res.push_str(&rest[start..start + 2 + end + 2]);
            }
            rest = &after[end + 2..];
        }
        res
    };
    let mut out = String::new();
    let mut in_fence = false;
    for line in source.split_inclusive('\n') {
        let is_fence = line.trim_start().starts_with("```");
        if is_fence {
            in_fence = !in_fence;
            out.push_str(line);
            continue;
        }
        if in_fence {
            out.push_str(line);
            continue;
        }
        let parts: Vec<&str> = line.split('`').collect();
        for (i, p) in parts.iter().enumerate() {
            if i > 0 {
                out.push('`');
            }
            if i % 2 == 0 {
                out.push_str(&rw(p));
            } else {
                out.push_str(p);
            }
        }
    }
    out
}
