pub fn render_markdown(source: &str) -> String {
    let (mut blocks, mut code) = (Vec::<(String, String, String)>::new(), false);
    for l in source.lines() {
        if let Some(lg) = l.trim_start().strip_prefix("```") {
            code = !code;
            let cls = (!lg.trim().is_empty()).then_some(format!(" class=\"language-{}\"", escape_html(lg.trim()))).unwrap_or_default();
            if code { blocks.push((format!("<pre><code{cls}>"), "</code></pre>".into(), String::new())); }
            continue;
        }
        if code { blocks.last_mut().map(|b| b.2 += &escape_html(&format!("{l}\n"))); continue; }
        let h = l.trim_end().split_once(' ').filter(|(k, _)| k.trim_matches('#').is_empty() && (1..=6).contains(&k.len()));
        let ul = l.strip_prefix("- ").or(l.strip_prefix("* "));
        let ol = l.split_once(". ").filter(|(n, _)| !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()));
        let (t, it) = h.map(|(k, r)| (format!("h{}", k.len()), render_inline(r.trim())))
            .or(ul.map(|s| ("ul".into(), format!("<li>{}</li>\n", render_inline(s.trim())))))
            .or(ol.map(|(_, s)| ("ol".into(), format!("<li>{}</li>\n", render_inline(s.trim())))))
            .unwrap_or(((!l.trim().is_empty()).then_some("p").unwrap_or("").into(), render_inline(l.trim())));
        let open = (!t.is_empty()).then_some(format!("<{t}>")).unwrap_or_default();
        if let Some(b) = blocks.last_mut().filter(|b| b.0 == open).filter(|_| ["ul", "ol", "p"].contains(&t.as_str())) {
            b.2 += &format!("{}{it}", (t == "p").then_some(" ").unwrap_or(""));
        } else { blocks.push((open, format!("</{t}>"), it)); }
    }
    blocks.into_iter().filter(|b| !b.0.is_empty()).map(|(o, c, b)| format!("{o}{b}{c}")).collect::<Vec<_>>().join("\n")
}
