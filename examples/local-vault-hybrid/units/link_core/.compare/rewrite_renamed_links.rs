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
