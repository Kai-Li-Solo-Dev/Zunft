

pub fn escape_html(input: &str) -> String {
    input
        .replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
}

pub fn render_inline(text: &str) -> String {
    let mut out = String::new();
    let mut s = text;
    while !s.is_empty() {
        if let Some((a, b)) = s.strip_prefix('`').and_then(|r| r.split_once('`')) {
            out.push_str(&format!("<code>{}</code>", escape_html(a)));
            s = b;
        } else if let Some((a, b)) = s.strip_prefix("[[").and_then(|r| r.split_once("]]")) {
            let (t, d) = a.split_once('|').unwrap_or((a, a));
            out.push_str(&format!(
                "<a class=\"wikilink\" data-target=\"{}\">{}</a>",
                escape_html(&t.trim().to_lowercase()),
                escape_html(d.trim())
            ));
            s = b;
        } else if let Some(((l, u), r)) = s
            .strip_prefix('[')
            .and_then(|r| r.split_once("]("))
            .and_then(|(l, r)| r.split_once(')').map(|(u, rest)| ((l, u), rest)))
        {
            out.push_str(&format!("<a href=\"{}\">{}</a>", escape_html(u), render_inline(l)));
            s = r;
        } else if let Some((a, b)) = s.strip_prefix("**").and_then(|r| r.split_once("**")) {
            out.push_str(&format!("<strong>{}</strong>", render_inline(a)));
            s = b;
        } else if let Some((a, b)) = s.strip_prefix('*').and_then(|r| r.split_once('*')) {
            out.push_str(&format!("<em>{}</em>", render_inline(a)));
            s = b;
        } else if let Some(c) = s.chars().next() {
            out.push_str(&escape_html(&c.to_string()));
            s = &s[c.len_utf8()..];
        } else {
            break;
        }
    }
    out
}

pub fn render_markdown(source: &str) -> String {
    let (mut blocks, mut code) = (Vec::<(String, String, String)>::new(), false);
    for l in source.lines() {
        if let Some(lg) = l.strip_prefix("```") {
            code = !code;
            let cls = (!lg.trim().is_empty()).then_some(format!(" class=\"language-{}\"", escape_html(lg.trim()))).unwrap_or_default();
            if code { blocks.push((format!("<pre><code{cls}>"), "</code></pre>".into(), String::new())); }
            continue;
        }
        if code {
            if let Some(b) = blocks.last_mut() { b.2 += &escape_html(&format!("{l}\n")); }
            continue;
        }
        let h = l.split_once(' ').filter(|(k, _)| k.trim_matches('#').is_empty());
        let ul = l.strip_prefix("- ").or(l.strip_prefix("* "));
        let ol = l.split_once(". ").filter(|(n, _)| n.bytes().all(|b| b.is_ascii_digit()));
        let (t, it) = h.map(|(k, r)| (format!("h{}", k.len()), render_inline(r.trim())))
            .or(ul.map(|s| ("ul".into(), format!("<li>{}</li>", render_inline(s)))))
            .or(ol.map(|(_, s)| ("ol".into(), format!("<li>{}</li>", render_inline(s)))))
            .unwrap_or((if l.trim().is_empty() { "" } else { "p" }.into(), render_inline(l)));
        let open = (!t.is_empty()).then_some(format!("<{t}>")).unwrap_or_default();
        if let Some(b) = blocks.last_mut().filter(|b| b.0 == open && ["ul", "ol", "p"].contains(&t.as_str())) {
            b.2 += &format!("\n{it}");
        } else { blocks.push((open, format!("</{t}>"), it)); }
    }
    blocks.into_iter().filter(|b| !b.0.is_empty()).map(|(o, c, b)| format!("{o}{b}{c}")).collect::<Vec<_>>().join("\n")
}
