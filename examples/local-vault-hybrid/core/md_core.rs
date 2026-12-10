//! md_core — shared type definitions.
//!
//! The three public functions (`escape_html`, `render_inline`,
//! `render_markdown`) all operate directly on `&str` and return `String`.
//! No shared structs, enums, or traits are required for this unit.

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

pub fn render_markdown(source: &str) -> String {
    let (mut blocks, mut code) = (Vec::<(String, String, String)>::new(), false);
    for l in source.lines() {
        if let Some(lg) = l.trim_start().strip_prefix("```") {
            code = !code;
            let cls = (!lg.trim().is_empty())
                .then_some(format!(" class=\"language-{}\"", escape_html(lg.trim())))
                .unwrap_or_default();
            if code {
                blocks.push((format!("<pre><code{cls}>"), "</code></pre>".into(), String::new()));
            }
            continue;
        }
        if code {
            if let Some(b) = blocks.last_mut() {
                b.2 += &escape_html(&format!("{l}\n"));
            }
            continue;
        }
        let h = l
            .trim_end()
            .split_once(' ')
            .filter(|(k, _)| k.trim_matches('#').is_empty() && (1..=6).contains(&k.len()));
        let ul = l.strip_prefix("- ").or(l.strip_prefix("* "));
        let ol = l
            .split_once(". ")
            .filter(|(n, _)| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()));
        let (t, it) = h
            .map(|(k, r)| (format!("h{}", k.len()), render_inline(r.trim())))
            .or(ul.map(|s| ("ul".into(), format!("<li>{}</li>\n", render_inline(s.trim())))))
            .or(ol.map(|(_, s)| ("ol".into(), format!("<li>{}</li>\n", render_inline(s.trim())))))
            .unwrap_or((
                (!l.trim().is_empty()).then_some("p").unwrap_or("").into(),
                render_inline(l.trim()),
            ));
        let open = (!t.is_empty()).then_some(format!("<{t}>")).unwrap_or_default();
        if let Some(b) = blocks
            .last_mut()
            .filter(|b| b.0 == open)
            .filter(|_| ["ul", "ol", "p"].contains(&t.as_str()))
        {
            b.2 += &format!("{}{it}", (t == "p").then_some(" ").unwrap_or(""));
        } else {
            blocks.push((open, format!("</{t}>"), it));
        }
    }
    blocks
        .into_iter()
        .filter(|b| !b.0.is_empty())
        .map(|(o, c, b)| format!("{o}{b}{c}"))
        .collect::<Vec<_>>()
        .join("\n")
}
