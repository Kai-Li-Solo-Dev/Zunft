//! Block-level CommonMark subset renderer. Inline rules come from `inline.rs`.
//! Supported: ATX headings, paragraphs, `-`/`*` and `1.` lists, fenced code
//! blocks with an optional language, code spans, `**bold**`, `*italic*`,
//! `[text](url)` links, `[[wiki]]` links and `#tags`. All other text (including
//! raw HTML) is HTML-escaped.

use crate::inline::{extract_tags, segments, Segment};
use crate::links::WikiLink;

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct ParsedNote {
    pub html: String,
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}

pub fn render_html(src: &str) -> String {
    parse_note(src).html
}

/// Render HTML and collect wiki-links and tags in one pass.
pub fn parse_note(src: &str) -> ParsedNote {
    let lines: Vec<&str> = src.lines().collect();
    let mut r = Renderer::default();
    let mut i = 0usize;
    while i < lines.len() {
        let line = lines[i];
        if line.trim().is_empty() {
            i += 1;
            continue;
        }
        if is_fence_open(line) {
            let info = line.trim_start().trim_start_matches('`').trim();
            let lang = info.split_whitespace().next().unwrap_or("");
            i += 1;
            let start = i;
            while i < lines.len() && !is_fence_close(lines[i]) {
                i += 1;
            }
            r.code_block(lang, &lines[start..i]);
            i += 1; // skip closing fence, or step past end of input
            continue;
        }
        if let Some((level, content)) = heading(line) {
            r.heading(level, content);
            i += 1;
            continue;
        }
        if list_marker(line).is_some() {
            i = r.list(&lines, i);
            continue;
        }
        let start = i;
        while i < lines.len() && !lines[i].trim().is_empty() && !is_block_start(lines[i]) {
            i += 1;
        }
        r.paragraph(&lines[start..i]);
    }
    r.finish()
}

/// Opening fence: a line whose first non-space characters are three backticks.
pub fn is_fence_open(line: &str) -> bool {
    line.trim_start().starts_with("```")
}

/// Closing fence: a line made only of backticks (three or more), ignoring whitespace.
pub fn is_fence_close(line: &str) -> bool {
    let t = line.trim();
    t.len() >= 3 && t.bytes().all(|b| b == b'`')
}

fn is_block_start(line: &str) -> bool {
    is_fence_open(line) || heading(line).is_some() || list_marker(line).is_some()
}

/// ATX heading: returns (level, content) with an optional closing `#` run removed.
fn heading(line: &str) -> Option<(usize, &str)> {
    let t = line.trim_start();
    let level = t.bytes().take_while(|&c| c == b'#').count();
    if level == 0 || level > 6 {
        return None;
    }
    let rest = &t[level..];
    if !rest.is_empty() && !rest.starts_with(' ') && !rest.starts_with('\t') {
        return None;
    }
    let content = rest.trim();
    let without = content.trim_end_matches('#');
    let content = if without.is_empty() {
        ""
    } else if without.ends_with(' ') {
        without.trim_end()
    } else {
        content
    };
    Some((level, content))
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ListKind {
    Unordered,
    Ordered,
}

fn list_marker(line: &str) -> Option<(ListKind, &str)> {
    let t = line.trim_start();
    if t.starts_with("- ") || t.starts_with("* ") {
        return Some((ListKind::Unordered, &t[2..]));
    }
    let digits = t.bytes().take_while(|c| c.is_ascii_digit()).count();
    if digits > 0 && t[digits..].starts_with(". ") {
        return Some((ListKind::Ordered, &t[digits + 2..]));
    }
    None
}

#[derive(Default)]
struct Renderer {
    html: String,
    links: Vec<WikiLink>,
    tags: Vec<String>,
}

impl Renderer {
    fn code_block(&mut self, lang: &str, body: &[&str]) {
        let class: String = lang
            .chars()
            .filter(|c| c.is_alphanumeric() || matches!(c, '-' | '_' | '+' | '.'))
            .collect();
        let mut code = String::new();
        for l in body {
            code.push_str(l);
            code.push('\n');
        }
        if class.is_empty() {
            self.html.push_str("<pre><code>");
        } else {
            self.html.push_str(&format!("<pre><code class=\"language-{}\">", class));
        }
        self.html.push_str(&escape_html(&code));
        self.html.push_str("</code></pre>\n");
    }

    fn heading(&mut self, level: usize, content: &str) {
        let inner = self.inline(content);
        self.html.push_str(&format!("<h{level}>{inner}</h{level}>\n"));
    }

    fn paragraph(&mut self, lines: &[&str]) {
        let mut parts = Vec::with_capacity(lines.len());
        for l in lines {
            parts.push(self.inline(l.trim()));
        }
        self.html.push_str(&format!("<p>{}</p>\n", parts.join("\n")));
    }

    /// Render a list starting at `i`; returns the index of the first line after it.
    fn list(&mut self, lines: &[&str], mut i: usize) -> usize {
        let kind = match list_marker(lines[i]) {
            Some((k, _)) => k,
            None => return i + 1,
        };
        let mut items: Vec<String> = Vec::new();
        while i < lines.len() {
            let line = lines[i];
            if let Some((k, text)) = list_marker(line) {
                if k != kind {
                    break;
                }
                items.push(text.trim().to_string());
            } else if line.trim().is_empty() || is_block_start(line) {
                break;
            } else if let Some(last) = items.last_mut() {
                // Lazy continuation line belongs to the previous item.
                last.push(' ');
                last.push_str(line.trim());
            } else {
                break;
            }
            i += 1;
        }
        let tag = if kind == ListKind::Ordered { "ol" } else { "ul" };
        self.html.push_str(&format!("<{tag}>\n"));
        for item in items {
            let inner = self.inline(&item);
            self.html.push_str(&format!("<li>{inner}</li>\n"));
        }
        self.html.push_str(&format!("</{tag}>\n"));
        i
    }

    fn finish(mut self) -> ParsedNote {
        self.tags.sort();
        self.tags.dedup();
        ParsedNote { html: self.html, links: self.links, tags: self.tags }
    }

    /// Render one line of inline content and record its links and tags.
    fn inline(&mut self, line: &str) -> String {
        self.tags.extend(extract_tags(line));
        let mut out = String::new();
        for seg in segments(line) {
            match seg {
                Segment::Code { text } => {
                    out.push_str("<code>");
                    out.push_str(&escape_html(text));
                    out.push_str("</code>");
                }
                Segment::Wiki(w) => {
                    let display = w
                        .alias
                        .map(str::trim)
                        .filter(|s| !s.is_empty())
                        .unwrap_or(w.target);
                    self.links.push(WikiLink {
                        target: w.target.to_string(),
                        display: display.to_string(),
                    });
                    out.push_str(&format!(
                        "<a class=\"wikilink\" data-target=\"{}\">{}</a>",
                        escape_attr(w.target),
                        escape_html(display)
                    ));
                }
                Segment::Text { text, .. } => out.push_str(&format_text(text)),
            }
        }
        out
    }
}

/// Emphasis and links inside plain text (no code, no wiki-links here).
fn format_text(t: &str) -> String {
    let b = t.as_bytes();
    let mut out = String::new();
    let mut last = 0usize;
    let mut i = 0usize;
    while i < b.len() {
        match b[i] {
            b'[' => {
                if let Some((label_end, close)) = link_at(t, i) {
                    let url = t[label_end + 2..close].trim();
                    if is_safe_url(url) {
                        out.push_str(&escape_html(&t[last..i]));
                        out.push_str(&format!(
                            "<a href=\"{}\">{}</a>",
                            escape_attr(url),
                            format_text(&t[i + 1..label_end])
                        ));
                        i = close + 1;
                        last = i;
                        continue;
                    }
                }
            }
            b'*' if b.get(i + 1) == Some(&b'*') => {
                if let Some(close) = t[i + 2..].find("**").map(|p| p + i + 2) {
                    if close > i + 2 {
                        out.push_str(&escape_html(&t[last..i]));
                        out.push_str(&format!("<strong>{}</strong>", format_text(&t[i + 2..close])));
                        i = close + 2;
                        last = i;
                        continue;
                    }
                }
            }
            b'*' => {
                if let Some(close) = t[i + 1..].find('*').map(|p| p + i + 1) {
                    if close > i + 1 {
                        out.push_str(&escape_html(&t[last..i]));
                        out.push_str(&format!("<em>{}</em>", format_text(&t[i + 1..close])));
                        i = close + 1;
                        last = i;
                        continue;
                    }
                }
            }
            _ => {}
        }
        i += 1;
    }
    out.push_str(&escape_html(&t[last..]));
    out
}

/// For `[label](url)` starting at `i`, return (index of `]`, index of `)`).
fn link_at(t: &str, i: usize) -> Option<(usize, usize)> {
    let label_end = t[i + 1..].find(']')? + i + 1;
    if !t[label_end + 1..].starts_with('(') {
        return None;
    }
    let close = t[label_end + 2..].find(')')? + label_end + 2;
    Some((label_end, close))
}

fn is_safe_url(url: &str) -> bool {
    let u = url.trim().to_ascii_lowercase();
    !u.is_empty() && !(u.starts_with("javascript:") || u.starts_with("data:") || u.starts_with("vbscript:"))
}

pub fn escape_html(s: &str) -> String {
    let mut o = String::with_capacity(s.len());
    for c in s.chars() {
        match c {
            '&' => o.push_str("&amp;"),
            '<' => o.push_str("&lt;"),
            '>' => o.push_str("&gt;"),
            _ => o.push(c),
        }
    }
    o
}

pub fn escape_attr(s: &str) -> String {
    escape_html(s).replace('"', "&quot;")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn headings() {
        let html = render_html("# A\n\n###### B\n\n####### C\n\n## Title ##");
        assert!(html.contains("<h1>A</h1>\n"));
        assert!(html.contains("<h6>B</h6>\n"));
        assert!(html.contains("<p>####### C</p>\n"));
        assert!(html.contains("<h2>Title</h2>\n"));
    }

    #[test]
    fn inline_formatting_and_code_escaping() {
        assert_eq!(
            render_html("Hello **bold** and *it* and `x<y`"),
            "<p>Hello <strong>bold</strong> and <em>it</em> and <code>x&lt;y</code></p>\n"
        );
    }

    #[test]
    fn raw_html_is_escaped() {
        assert_eq!(
            render_html("<script>alert(1)</script> & done"),
            "<p>&lt;script&gt;alert(1)&lt;/script&gt; &amp; done</p>\n"
        );
    }

    #[test]
    fn lists() {
        assert_eq!(
            render_html("- a\n* b\n  more\n\n1. one\n2. two"),
            "<ul>\n<li>a</li>\n<li>b more</li>\n</ul>\n<ol>\n<li>one</li>\n<li>two</li>\n</ol>\n"
        );
    }

    #[test]
    fn fenced_code_with_language_is_escaped() {
        assert_eq!(
            render_html("```rust\nlet a = <b>&;\n```\nafter"),
            "<pre><code class=\"language-rust\">let a = &lt;b&gt;&amp;;\n</code></pre>\n<p>after</p>\n"
        );
    }

    #[test]
    fn unclosed_fence_runs_to_end() {
        assert_eq!(render_html("```\n# not heading"), "<pre><code># not heading\n</code></pre>\n");
    }

    #[test]
    fn links_and_unsafe_urls() {
        assert_eq!(
            render_html("[site](https://ex.com/a?b=1&c=2)"),
            "<p><a href=\"https://ex.com/a?b=1&amp;c=2\">site</a></p>\n"
        );
        assert!(!render_html("[x](javascript:alert(1))").contains("<a "));
    }

    #[test]
    fn wikilinks_collect_and_render_display_text() {
        let p = parse_note("See [[Project Alpha|the alpha]] and [[beta]].");
        assert!(p.html.contains(r#"<a class="wikilink" data-target="Project Alpha">the alpha</a>"#));
        assert!(p.html.contains(r#"<a class="wikilink" data-target="beta">beta</a>"#));
        assert_eq!(p.links[0], WikiLink { target: "Project Alpha".into(), display: "the alpha".into() });
        assert_eq!(p.links[1], WikiLink { target: "beta".into(), display: "beta".into() });
    }

    #[test]
    fn links_and_tags_ignored_inside_code() {
        let p = parse_note("```\n[[Nope]] #nope\n```\n`[[Nope2]] #nope2`\n");
        assert!(p.links.is_empty());
        assert!(p.tags.is_empty());
    }

    #[test]
    fn tags_collected_and_sorted() {
        let p = parse_note("#Project and #2024 and text#no #a/b-c\n\n# Title #topic");
        assert_eq!(p.tags, vec!["a/b-c", "project", "topic"]);
    }
}
