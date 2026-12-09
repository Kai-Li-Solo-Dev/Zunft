pub fn render_markdown(source: &str) -> String {
    let (mut blocks, mut code) = (Vec::<(String, String, String)>::new(), false);
    for l in source.lines() {
        if let Some(lg) = l.strip_prefix("```") {
            code = !code;
            let cls = (!lg.trim().is_empty()).then_some(format!(" class=\"language-{}\"", escape_html(lg.trim()))).unwrap_or_default();
            if code { blocks.push((format!("<pre><code{cls}>"), "</code></pre>".into(), String::new())); }
            continue;
        }
        if code { blocks.last_mut().map(|b| b.2 += &escape_html(&format!("{l}\n"))); continue; }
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
