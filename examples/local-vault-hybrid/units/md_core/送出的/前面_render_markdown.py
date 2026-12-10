pub fn escape_html(input: &str) -> String {
    let mut out = String::with_capacity(input.len());
    for c in input.chars() {
        match c {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            _ => out.push(c),
        }
    }
    out
}


pub fn render_inline(text: &str) -> String {
    let (mut out, mut s) = (String::new(), text);
    while !s.is_empty() {
        if let Some((a, b)) = s.strip_prefix('`').and_then(|r| r.split_once('`')) {
            out += &format!("<code>{}</code>", escape_html(a));
            s = b;
        } else if let Some((a, b)) = s.strip_prefix("[[").and_then(|r| r.split_once("]]")) {
            let (t, d) = a.split_once('|').unwrap_or((a, a));
            let lo = t.trim().to_lowercase();
            let norm = lo.strip_suffix(".md").unwrap_or(&lo).split_whitespace().collect::<Vec<_>>().join(" ");
            out += &format!("<a class=\"wikilink\" data-target=\"{}\">{}</a>", escape_html(&norm), escape_html(d.trim()));
            s = b;
        } else if let Some(((l, u), r)) = s.strip_prefix('[').and_then(|r| r.split_once("](")).and_then(|(l, r)| r.split_once(')').map(|(u, rest)| ((l, u), rest))) {
            out += &format!("<a href=\"{}\">{}</a>", escape_html(u), render_inline(l));
            s = r;
        } else if let Some((a, b)) = s.strip_prefix("**").and_then(|r| r.split_once("**")) {
            out += &format!("<strong>{}</strong>", render_inline(a));
            s = b;
        } else if let Some((a, b)) = s.strip_prefix('*').and_then(|r| r.split_once('*')).filter(|(a, _)| !a.is_empty()) {
            out += &format!("<em>{}</em>", render_inline(a));
            s = b;
        } else {
            let c = s.chars().next().unwrap_or(' ');
            out += &escape_html(&c.to_string());
            s = &s[c.len_utf8()..];
        }
    }
    out
}
