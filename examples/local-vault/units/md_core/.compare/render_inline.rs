pub fn render_inline(text: &str) -> String {
    let (mut out, mut s) = (String::new(), text);
    while !s.is_empty() {
        if let Some((a, b)) = s.strip_prefix('`').and_then(|r| r.split_once('`')) {
            out.push_str(&format!("<code>{}</code>", escape_html(a))); s = b;
        } else if let Some((a, b)) = s.strip_prefix("[[").and_then(|r| r.split_once("]]")) {
            let (t, d) = a.split_once('|').unwrap_or((a, a));
            out.push_str(&format!("<a class=\"wikilink\" data-target=\"{}\">{}</a>", escape_html(&t.trim().to_lowercase()), escape_html(d.trim()))); s = b;
        } else if let Some(((l, u), r)) = s.strip_prefix('[').and_then(|r| r.split_once("](")).and_then(|(l, r)| r.split_once(')').map(|(u, rest)| ((l, u), rest))) {
            out.push_str(&format!("<a href=\"{}\">{}</a>", escape_html(u), render_inline(l))); s = r;
        } else if let Some((a, b)) = s.strip_prefix("**").and_then(|r| r.split_once("**")) {
            out.push_str(&format!("<strong>{}</strong>", render_inline(a))); s = b;
        } else if let Some((a, b)) = s.strip_prefix('*').and_then(|r| r.split_once('*')) {
            out.push_str(&format!("<em>{}</em>", render_inline(a))); s = b;
        } else {
            let c = s.chars().next().unwrap();
            out.push_str(&escape_html(&c.to_string())); s = &s[c.len_utf8()..];
        }
    }
    out
}
