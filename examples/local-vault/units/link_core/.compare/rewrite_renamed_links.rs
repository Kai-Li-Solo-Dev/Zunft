pub fn rewrite_renamed_links(source: &str, old_title: &str, new_title: &str) -> String {
    let (ok, mut fence) = (normalize_note_key(old_title), false);
    let rw = |c: &str| {
        let mut it = c.split("[[");
        it.fold(it.next().unwrap_or("").to_string(), |a, seg| {
            let Some((inn, tail)) = seg.split_once("]]") else { return format!("{a}[[{seg}"); };
            let (t, al) = inn.split_once('|').unwrap_or((inn, ""));
            let r = match (normalize_note_key(t) == ok, al) {
                (false, _) => format!("[[{inn}]]"),
                (true, "") => format!("[[{new_title}]]"),
                (true, x) => format!("[[{new_title}|{x}]]"),
            };
            format!("{a}{r}{tail}")
        })
    };
    source.split_inclusive('\n').map(|l| {
        if l.trim_start().starts_with("```") { fence = !fence; return l.into(); }
        if fence { return l.into(); }
        l.split('`').enumerate().map(|(i, c)| if i % 2 == 1 { c.into() } else { rw(c) }).collect::<Vec<String>>().join("`")
    }).collect()
}
