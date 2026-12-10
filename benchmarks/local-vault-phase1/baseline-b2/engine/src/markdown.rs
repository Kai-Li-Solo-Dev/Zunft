//! Markdown -> HTML renderer for a CommonMark subset:
//! ATX headings, paragraphs, flat `-`/`*`/`1.` lists, fenced code blocks,
//! code spans, `**strong**`, `*em*`, `[text](url)`, wiki-links and tags.
//! All user text is HTML-escaped; only markup produced here is emitted raw.

use crate::links::normalize_title;
use crate::scan::{
    backtick_run, char_at, code_span_at, code_span_content, escape_at, fence_open, is_fence_close,
    tag_at, wikilink_at,
};

/// Escapes `&`, `<`, `>` for HTML text content.
pub fn escape_html(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for c in s.chars() {
        match c {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            _ => out.push(c),
        }
    }
    out
}

/// Escapes text for use inside a double-quoted HTML attribute.
pub fn escape_attr(s: &str) -> String {
    escape_html(s).replace('"', "&quot;")
}

/// Percent-encodes a normalized target for use in a URL fragment.
fn encode_target(s: &str) -> String {
    let mut out = String::new();
    for b in s.bytes() {
        if b.is_ascii_alphanumeric() || b"-_.~/".contains(&b) {
            out.push(b as char);
        } else {
            out.push_str(&format!("%{:02X}", b));
        }
    }
    out
}

/// Neutralises script-capable URL schemes.
fn safe_url(url: &str) -> &str {
    let lower = url.trim().to_ascii_lowercase();
    if lower.starts_with("javascript:") || lower.starts_with("vbscript:") || lower.starts_with("data:") {
        "#"
    } else {
        url
    }
}

/// Renders a full Markdown document to HTML.
pub fn render_html(src: &str) -> String {
    let lines: Vec<&str> = src.lines().collect();
    let mut r = Renderer::default();
    let mut i = 0;
    while i < lines.len() {
        let line = lines[i];
        if let Some(open) = fence_open(line) {
            r.flush();
            let mut body: Vec<&str> = Vec::new();
            i += 1;
            while i < lines.len() && !is_fence_close(lines[i], &open) {
                body.push(lines[i]);
                i += 1;
            }
            i += 1; // skip closing fence (or run past the end)
            let lang = open.info.split_whitespace().next().unwrap_or("");
            r.out.push_str("<pre><code");
            if !lang.is_empty() {
                r.out.push_str(&format!(" class=\"language-{}\"", escape_attr(lang)));
            }
            r.out.push('>');
            for b in &body {
                r.out.push_str(&escape_html(b));
                r.out.push('\n');
            }
            r.out.push_str("</code></pre>\n");
            continue;
        }
        i += 1;
        if line.trim().is_empty() {
            r.flush();
        } else if let Some((level, text)) = atx_heading(line) {
            r.flush();
            r.out.push_str(&format!("<h{level}>{}</h{level}>\n", render_inline(text)));
        } else if let Some(item) = list_item(line) {
            r.flush_para();
            if r.list.as_ref().map(|l| l.ordered) != Some(item.ordered) {
                r.flush_list();
                r.list = Some(List { ordered: item.ordered, start: item.number, items: Vec::new() });
            }
            r.list.as_mut().unwrap().items.push(item.text.to_string());
        } else if let (Some(list), true) = (r.list.as_mut(), line.starts_with([' ', '\t'])) {
            let last = list.items.last_mut().expect("lists always have an item");
            last.push('\n');
            last.push_str(line.trim());
        } else {
            r.flush_list();
            r.para.push(line.trim().to_string());
        }
    }
    r.flush();
    r.out
}

#[derive(Default)]
struct Renderer {
    out: String,
    para: Vec<String>,
    list: Option<List>,
}

struct List {
    ordered: bool,
    start: u64,
    items: Vec<String>,
}

impl Renderer {
    fn flush_para(&mut self) {
        if !self.para.is_empty() {
            let text = self.para.join("\n");
            self.out.push_str(&format!("<p>{}</p>\n", render_inline(&text)));
            self.para.clear();
        }
    }
    fn flush_list(&mut self) {
        if let Some(list) = self.list.take() {
            let tag = if list.ordered { "ol" } else { "ul" };
            if list.ordered && list.start != 1 {
                self.out.push_str(&format!("<ol start=\"{}\">\n", list.start));
            } else {
                self.out.push_str(&format!("<{tag}>\n"));
            }
            for item in &list.items {
                self.out.push_str(&format!("<li>{}</li>\n", render_inline(item)));
            }
            self.out.push_str(&format!("</{tag}>\n"));
        }
    }
    fn flush(&mut self) {
        self.flush_para();
        self.flush_list();
    }
}

fn atx_heading(line: &str) -> Option<(usize, &str)> {
    let indent = line.bytes().take_while(|b| *b == b' ').count();
    if indent > 3 {
        return None;
    }
    let rest = &line[indent..];
    let level = rest.bytes().take_while(|b| *b == b'#').count();
    if level == 0 || level > 6 {
        return None;
    }
    let after = &rest[level..];
    if !after.is_empty() && !after.starts_with([' ', '\t']) {
        return None;
    }
    let mut text = after.trim();
    // optional closing sequence: " ###"
    let trimmed = text.trim_end_matches('#');
    if trimmed.is_empty() {
        text = "";
    } else if trimmed.len() != text.len() && trimmed.ends_with([' ', '\t']) {
        text = trimmed.trim_end();
    }
    Some((level, text))
}

struct ListItem<'a> {
    ordered: bool,
    number: u64,
    text: &'a str,
}

fn list_item(line: &str) -> Option<ListItem<'_>> {
    let indent = line.bytes().take_while(|b| *b == b' ').count();
    if indent > 3 {
        return None;
    }
    let rest = &line[indent..];
    if rest.starts_with("- ") || rest.starts_with("* ") {
        return Some(ListItem { ordered: false, number: 0, text: rest[2..].trim() });
    }
    let digits = rest.bytes().take_while(|b| b.is_ascii_digit()).count();
    if (1..=9).contains(&digits) && rest[digits..].starts_with(". ") {
        let number = rest[..digits].parse().ok()?;
        return Some(ListItem { ordered: true, number, text: rest[digits + 2..].trim() });
    }
    None
}

/// Renders inline Markdown (no block structure) to HTML.
pub fn render_inline(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 16);
    let mut i = 0;
    let mut prev: Option<char> = None;
    while i < s.len() {
        let c = char_at(s, i).unwrap();
        if let Some(e) = escape_at(s, i) {
            push_escaped_char(&mut out, e);
            i += 1 + e.len_utf8();
            prev = Some(e);
            continue;
        }
        match c {
            '`' => {
                if let Some((end, raw)) = code_span_at(s, i) {
                    let content = code_span_content(raw);
                    out.push_str(&format!("<code>{}</code>", escape_html(content)));
                    i = end;
                } else {
                    let n = backtick_run(s, i);
                    out.push_str(&s[i..i + n]);
                    i += n;
                }
                prev = Some('`');
                continue;
            }
            '[' => {
                if let Some((end, link)) = wikilink_at(s, i) {
                    let norm = normalize_title(&link.target);
                    let shown = match &link.display {
                        Some(d) => d.clone(),
                        None => match &link.fragment {
                            Some(f) => format!("{} > {}", link.target, f),
                            None => link.target.clone(),
                        },
                    };
                    let mut href = format!("#/{}", encode_target(&norm));
                    if let Some(f) = &link.fragment {
                        href.push('#');
                        href.push_str(&encode_target(f));
                    }
                    out.push_str(&format!(
                        "<a class=\"wikilink\" data-target=\"{}\" href=\"{}\">{}</a>",
                        escape_attr(&norm),
                        escape_attr(&href),
                        escape_html(&shown)
                    ));
                    i = end;
                    prev = Some(']');
                    continue;
                }
                if let Some((end, text, url)) = link_at(s, i) {
                    out.push_str(&format!(
                        "<a href=\"{}\">{}</a>",
                        escape_attr(safe_url(url)),
                        render_inline(text)
                    ));
                    i = end;
                    prev = Some(')');
                    continue;
                }
            }
            '*' => {
                if s[i..].starts_with("**") && opens(s, i + 2) {
                    if let Some(close) = find_closing(s, i + 2, true) {
                        out.push_str(&format!("<strong>{}</strong>", render_inline(&s[i + 2..close])));
                        i = close + 2;
                        prev = Some('*');
                        continue;
                    }
                } else if !s[i..].starts_with("**") && opens(s, i + 1) {
                    if let Some(close) = find_closing(s, i + 1, false) {
                        out.push_str(&format!("<em>{}</em>", render_inline(&s[i + 1..close])));
                        i = close + 1;
                        prev = Some('*');
                        continue;
                    }
                }
            }
            '#' => {
                if let Some((end, name)) = tag_at(s, i, prev) {
                    out.push_str(&format!(
                        "<span class=\"tag\" data-tag=\"{}\">#{}</span>",
                        escape_attr(&name.to_lowercase()),
                        escape_html(name)
                    ));
                    prev = char_at(s, end - 1);
                    i = end;
                    continue;
                }
            }
            _ => {}
        }
        push_escaped_char(&mut out, c);
        prev = Some(c);
        i += c.len_utf8();
    }
    out
}

fn push_escaped_char(out: &mut String, c: char) {
    match c {
        '&' => out.push_str("&amp;"),
        '<' => out.push_str("&lt;"),
        '>' => out.push_str("&gt;"),
        _ => out.push(c),
    }
}

/// An emphasis opener must be followed by a non-whitespace character.
fn opens(s: &str, after: usize) -> bool {
    char_at(s, after).map(|c| !c.is_whitespace()).unwrap_or(false)
}

/// Finds the closing `**` (strong) or `*` (em) delimiter starting at `from`,
/// skipping code spans, wiki-links and escapes. The closer must follow a
/// non-whitespace character.
fn find_closing(s: &str, from: usize, strong: bool) -> Option<usize> {
    let mut j = from;
    while j < s.len() {
        let c = char_at(s, j).unwrap();
        if let Some(e) = escape_at(s, j) {
            j += 1 + e.len_utf8();
            continue;
        }
        if c == '`' {
            j = code_span_at(s, j).map(|(e, _)| e).unwrap_or(j + backtick_run(s, j));
            continue;
        }
        if c == '[' {
            if let Some((end, _)) = wikilink_at(s, j) {
                j = end;
                continue;
            }
        }
        if c == '*' {
            let prev_ok = j > from && !s[..j].ends_with(char::is_whitespace);
            let double = s[j..].starts_with("**");
            if strong {
                if double && prev_ok {
                    return Some(j);
                }
                if !double && opens(s, j + 1) {
                    // skip a nested *em* span
                    if let Some(close) = find_closing(s, j + 1, false) {
                        j = close + 1;
                        continue;
                    }
                }
            } else if double {
                if opens(s, j + 2) {
                    if let Some(close) = find_closing(s, j + 2, true) {
                        j = close + 2;
                        continue;
                    }
                }
                if prev_ok {
                    return Some(j);
                }
                j += 2;
                continue;
            } else if prev_ok {
                return Some(j);
            }
        }
        j += c.len_utf8();
    }
    None
}

/// Parses `[text](url)` at `i`, returning `(end, text, url)`.
fn link_at(s: &str, i: usize) -> Option<(usize, &str, &str)> {
    let bytes = s.as_bytes();
    let mut depth = 0usize;
    let mut j = i;
    let close = loop {
        if j >= bytes.len() {
            return None;
        }
        match bytes[j] {
            b'\\' => {
                j += 2;
                continue;
            }
            b'`' => {
                j = code_span_at(s, j).map(|(e, _)| e).unwrap_or(j + backtick_run(s, j));
                continue;
            }
            b'[' => depth += 1,
            b']' => {
                depth -= 1;
                if depth == 0 {
                    break j;
                }
            }
            _ => {}
        }
        j += 1;
    };
    if bytes.get(close + 1) != Some(&b'(') {
        return None;
    }
    let url_start = close + 2;
    let rel = s[url_start..].find(')')?;
    let url = s[url_start..url_start + rel].trim();
    if url.contains(char::is_whitespace) {
        return None;
    }
    Some((url_start + rel + 1, &s[i + 1..close], url))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn headings() {
        assert_eq!(render_html("# Hi"), "<h1>Hi</h1>\n");
        assert_eq!(render_html("###### Six ##"), "<h6>Six</h6>\n");
        assert_eq!(render_html("####### Seven"), "<p>####### Seven</p>\n");
        assert_eq!(render_html("#NoSpace"), "<p><span class=\"tag\" data-tag=\"nospace\">#NoSpace</span></p>\n");
    }

    #[test]
    fn paragraphs_and_escaping() {
        assert_eq!(render_html("a < b & c > d\nnext\n\nnew"), "<p>a &lt; b &amp; c &gt; d\nnext</p>\n<p>new</p>\n");
        assert_eq!(render_html("<script>alert(1)</script>"), "<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>\n");
    }

    #[test]
    fn lists() {
        assert_eq!(render_html("- a\n* b\n"), "<ul>\n<li>a</li>\n<li>b</li>\n</ul>\n");
        assert_eq!(render_html("1. a\n2. b"), "<ol>\n<li>a</li>\n<li>b</li>\n</ol>\n");
        assert_eq!(render_html("3. c"), "<ol start=\"3\">\n<li>c</li>\n</ol>\n");
        assert_eq!(render_html("- a\n1. b"), "<ul>\n<li>a</li>\n</ul>\n<ol>\n<li>b</li>\n</ol>\n");
        assert_eq!(render_html("text\n- item"), "<p>text</p>\n<ul>\n<li>item</li>\n</ul>\n");
    }

    #[test]
    fn fenced_code() {
        let html = render_html("```rust\nlet x = a < b && c;\n[[NoLink]] **no**\n```\nafter");
        assert_eq!(
            html,
            "<pre><code class=\"language-rust\">let x = a &lt; b &amp;&amp; c;\n[[NoLink]] **no**\n</code></pre>\n<p>after</p>\n"
        );
        assert_eq!(render_html("```\nopen"), "<pre><code>open\n</code></pre>\n");
    }

    #[test]
    fn inline_formatting() {
        assert_eq!(render_inline("**bold** and *it*"), "<strong>bold</strong> and <em>it</em>");
        assert_eq!(render_inline("*a **b** c*"), "<em>a <strong>b</strong> c</em>");
        assert_eq!(render_inline("**a *b* c**"), "<strong>a <em>b</em> c</strong>");
        assert_eq!(render_inline("2 * 3 * 4"), "2 * 3 * 4");
        assert_eq!(render_inline("`a<b>` & `` x`y ``"), "<code>a&lt;b&gt;</code> &amp; <code>x`y</code>");
        assert_eq!(render_inline("**`**`**"), "<strong><code>**</code></strong>");
        assert_eq!(render_inline("\\*not\\*"), "*not*");
    }

    #[test]
    fn links() {
        assert_eq!(render_inline("[a *b*](http://x.y/?a=1&b=2)"), "<a href=\"http://x.y/?a=1&amp;b=2\">a <em>b</em></a>");
        assert_eq!(render_inline("[x](javascript:alert(1))"), "<a href=\"#\">x</a>)");
        assert_eq!(render_inline("[no link]"), "[no link]");
    }

    #[test]
    fn wikilinks_render_display_text() {
        assert_eq!(
            render_inline("[[My Note|the <note>]]"),
            "<a class=\"wikilink\" data-target=\"my note\" href=\"#/my%20note\">the &lt;note&gt;</a>"
        );
        assert_eq!(
            render_inline("[[Note#Part]]"),
            "<a class=\"wikilink\" data-target=\"note\" href=\"#/note#Part\">Note &gt; Part</a>"
        );
        assert_eq!(render_inline("`[[Note]]`"), "<code>[[Note]]</code>");
    }
}
