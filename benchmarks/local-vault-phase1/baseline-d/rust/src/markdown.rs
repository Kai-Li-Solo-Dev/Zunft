//! Markdown to HTML for the CommonMark subset the engine supports.
//!
//! Block level: ATX headings, paragraphs, `-`/`*` lists, `1.` ordered lists,
//! and backtick fenced code blocks with an optional language class.
//! Inline level: code spans, `**strong**`, `*em*`, `[text](url)` and wiki-links.
//!
//! Text is HTML-escaped (`&`, `<`, `>`). Code bodies are escaped too.
//! Decisions: inline constructs do not cross line breaks; `javascript:`,
//! `data:` and `vbscript:` link targets are left as literal text.

use crate::links::{normalize_title, parse_wikilink_at, ParsedWikiLink};
use crate::scan::{code_span_ranges, fence_close, fence_open};

/// Escapes `&`, `<` and `>` for HTML text content.
pub fn escape_text(s: &str) -> String {
    s.replace('&', "&amp;").replace('<', "&lt;").replace('>', "&gt;")
}

/// Escapes text for a double-quoted HTML attribute value.
pub fn escape_attr(s: &str) -> String {
    escape_text(s).replace('"', "&quot;")
}

/// Renders a Markdown document (CommonMark subset) to an HTML fragment.
pub fn render_markdown(src: &str) -> String {
    let mut lines: Vec<&str> = src
        .split('\n')
        .map(|l| l.strip_suffix('\r').unwrap_or(l))
        .collect();
    if src.ends_with('\n') {
        lines.pop();
    }

    let mut out = String::new();
    let mut para: Vec<&str> = Vec::new();
    let mut list: Option<ListBlock> = None;
    let mut i = 0;

    while i < lines.len() {
        let line = lines[i];

        if let Some((n, info)) = fence_open(line) {
            flush_para(&mut out, &mut para);
            flush_list(&mut out, &mut list);
            let mut body = String::new();
            i += 1;
            while i < lines.len() && !fence_close(lines[i], n) {
                body.push_str(lines[i]);
                body.push('\n');
                i += 1;
            }
            i += 1; // skip the closing fence (or step past the end)
            out.push_str(&code_block_html(info, &body));
            continue;
        }

        if line.trim().is_empty() {
            flush_para(&mut out, &mut para);
            flush_list(&mut out, &mut list);
        } else if let Some((level, text)) = atx_heading(line) {
            flush_para(&mut out, &mut para);
            flush_list(&mut out, &mut list);
            out.push_str(&format!("<h{level}>{}</h{level}>\n", render_inline(text)));
        } else if let Some((ordered, num, text)) = list_item(line) {
            flush_para(&mut out, &mut para);
            let same_kind = matches!(list.as_ref(), Some(l) if l.ordered == ordered);
            if same_kind {
                if let Some(l) = list.as_mut() {
                    l.items.push(text.to_string());
                }
            } else {
                flush_list(&mut out, &mut list);
                list = Some(ListBlock {
                    ordered,
                    start: num,
                    items: vec![text.to_string()],
                });
            }
        } else if list.as_ref().is_some_and(|l| !l.items.is_empty()) {
            // Lazy continuation: an unmarked line extends the current item.
            if let Some(last) = list.as_mut().and_then(|l| l.items.last_mut()) {
                last.push(' ');
                last.push_str(line.trim());
            }
        } else {
            flush_list(&mut out, &mut list);
            para.push(line.trim());
        }
        i += 1;
    }

    flush_para(&mut out, &mut para);
    flush_list(&mut out, &mut list);
    out
}

/// Renders inline Markdown for a single line of text.
pub fn render_inline(line: &str) -> String {
    let mut out = String::new();
    let mut pos = 0;
    for r in code_span_ranges(line) {
        out.push_str(&render_text(&line[pos..r.start]));
        let span = &line[r.clone()];
        let ticks = span.bytes().take_while(|&b| b == b'`').count();
        out.push_str("<code>");
        out.push_str(&escape_text(&span[ticks..span.len() - ticks]));
        out.push_str("</code>");
        pos = r.end;
    }
    out.push_str(&render_text(&line[pos..]));
    out
}

struct ListBlock {
    ordered: bool,
    start: u64,
    items: Vec<String>,
}

fn flush_para(out: &mut String, para: &mut Vec<&str>) {
    if para.is_empty() {
        return;
    }
    let rendered: Vec<String> = para.iter().map(|l| render_inline(l)).collect();
    out.push_str("<p>");
    out.push_str(&rendered.join("\n"));
    out.push_str("</p>\n");
    para.clear();
}

fn flush_list(out: &mut String, list: &mut Option<ListBlock>) {
    let Some(block) = list.take() else {
        return;
    };
    if block.ordered {
        if block.start == 1 {
            out.push_str("<ol>\n");
        } else {
            out.push_str(&format!("<ol start=\"{}\">\n", block.start));
        }
    } else {
        out.push_str("<ul>\n");
    }
    for item in &block.items {
        out.push_str(&format!("<li>{}</li>\n", render_inline(item)));
    }
    out.push_str(if block.ordered { "</ol>\n" } else { "</ul>\n" });
}

fn code_block_html(info: &str, body: &str) -> String {
    let lang: String = info
        .split_whitespace()
        .next()
        .unwrap_or("")
        .chars()
        .filter(|c| c.is_alphanumeric() || matches!(c, '-' | '_' | '+' | '.'))
        .collect();
    let open = if lang.is_empty() {
        "<pre><code>".to_string()
    } else {
        format!("<pre><code class=\"language-{lang}\">")
    };
    format!("{open}{}</code></pre>\n", escape_text(body))
}

/// ATX heading: 1 to 6 `#` followed by a space or end of line.
/// Returns the level and the text with any closing `#` sequence removed.
fn atx_heading(line: &str) -> Option<(usize, &str)> {
    let indent = line.len() - line.trim_start().len();
    if indent > 3 {
        return None;
    }
    let t = line.trim_start();
    let n = t.bytes().take_while(|&b| b == b'#').count();
    if n == 0 || n > 6 {
        return None;
    }
    let rest = &t[n..];
    if !rest.is_empty() && !rest.starts_with(' ') && !rest.starts_with('\t') {
        return None;
    }
    let mut text = rest.trim();
    let stripped = text.trim_end_matches('#');
    if stripped.len() != text.len() && (stripped.is_empty() || stripped.ends_with(' ')) {
        text = stripped.trim_end();
    }
    Some((n, text))
}

/// List item marker: `- `, `* ` (unordered) or `N. ` (ordered).
/// Returns (ordered, start number, item text).
fn list_item(line: &str) -> Option<(bool, u64, &str)> {
    let t = line.trim_start();
    if let Some(rest) = t.strip_prefix("- ").or_else(|| t.strip_prefix("* ")) {
        return Some((false, 0, rest.trim()));
    }
    let digits = t.bytes().take_while(|b| b.is_ascii_digit()).count();
    if digits == 0 || digits > 9 {
        return None;
    }
    let rest = t[digits..].strip_prefix(". ")?;
    let num: u64 = t[..digits].parse().ok()?;
    Some((true, num, rest.trim()))
}

/// Renders inline constructs in text that contains no code spans.
fn render_text(s: &str) -> String {
    let mut out = String::new();
    let mut i = 0;
    while i < s.len() {
        let rest = &s[i..];

        if rest.starts_with("[[") {
            if let Some((len, link)) = parse_wikilink_at(rest) {
                out.push_str(&wikilink_html(&link));
                i += len;
                continue;
            }
        }

        if rest.starts_with('[') {
            if let Some((len, html)) = md_link_at(rest) {
                out.push_str(&html);
                i += len;
                continue;
            }
        }

        if rest.starts_with("**") {
            if let Some(end) = rest[2..].find("**") {
                let inner = &rest[2..2 + end];
                if is_emphasis_body(inner) {
                    out.push_str("<strong>");
                    out.push_str(&render_text(inner));
                    out.push_str("</strong>");
                    i += end + 4;
                    continue;
                }
            }
        }

        if rest.starts_with('*') {
            if let Some(end) = rest[1..].find('*') {
                let inner = &rest[1..1 + end];
                if is_emphasis_body(inner) {
                    out.push_str("<em>");
                    out.push_str(&render_text(inner));
                    out.push_str("</em>");
                    i += end + 2;
                    continue;
                }
            }
        }

        let ch = rest.chars().next().unwrap_or('\0');
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            c => out.push(c),
        }
        i += ch.len_utf8().max(1);
    }
    out
}

fn is_emphasis_body(inner: &str) -> bool {
    !inner.is_empty() && !inner.starts_with(' ') && !inner.ends_with(' ')
}

/// Inline link `[text](url)` at the start of `s`. Returns the token length and HTML.
fn md_link_at(s: &str) -> Option<(usize, String)> {
    let close = s.find(']')?;
    let text = &s[1..close];
    if text.is_empty() || text.contains('[') {
        return None;
    }
    let after = &s[close + 1..];
    let after = after.strip_prefix('(')?;
    let end_paren = after.find(')')?;
    let url = after[..end_paren].trim();
    if url.is_empty() {
        return None;
    }
    let lower = url.to_ascii_lowercase();
    if ["javascript:", "data:", "vbscript:"].iter().any(|p| lower.starts_with(p)) {
        return None;
    }
    let len = close + 1 + 1 + end_paren + 1;
    Some((
        len,
        format!("<a href=\"{}\">{}</a>", escape_attr(url), render_text(text)),
    ))
}

fn wikilink_html(link: &ParsedWikiLink) -> String {
    let display = link.alias.as_deref().unwrap_or(link.target.as_str());
    format!(
        "<a class=\"wikilink\" href=\"{}.html\" data-target=\"{}\">{}</a>",
        percent_encode(&normalize_title(&link.target)),
        escape_attr(&link.target),
        escape_text(display)
    )
}

fn percent_encode(s: &str) -> String {
    let mut out = String::new();
    for b in s.bytes() {
        if b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.' | b'~' | b'/') {
            out.push(b as char);
        } else {
            out.push_str(&format!("%{:02X}", b));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn headings_including_closing_hashes() {
        assert_eq!(render_markdown("# One"), "<h1>One</h1>\n");
        assert_eq!(render_markdown("### Three ###"), "<h3>Three</h3>\n");
        assert_eq!(render_markdown("####### seven"), "<p>####### seven</p>\n");
        assert_eq!(render_markdown("#tag"), "<p>#tag</p>\n");
    }

    #[test]
    fn paragraphs_join_lines_and_escape() {
        assert_eq!(
            render_markdown("a < b & c\nsecond > line\n\nnext"),
            "<p>a &lt; b &amp; c\nsecond &gt; line</p>\n<p>next</p>\n"
        );
    }

    #[test]
    fn unordered_and_ordered_lists() {
        assert_eq!(
            render_markdown("- a\n* b\n"),
            "<ul>\n<li>a</li>\n<li>b</li>\n</ul>\n"
        );
        assert_eq!(
            render_markdown("1. x\n2. y\n"),
            "<ol>\n<li>x</li>\n<li>y</li>\n</ol>\n"
        );
        assert_eq!(render_markdown("3. z\n"), "<ol start=\"3\">\n<li>z</li>\n</ol>\n");
        assert_eq!(
            render_markdown("- a\n  continued\n1. b\n"),
            "<ul>\n<li>a continued</li>\n</ul>\n<ol>\n<li>b</li>\n</ol>\n"
        );
    }

    #[test]
    fn fenced_code_is_escaped_and_not_inline_rendered() {
        let src = "```rust\nlet x = a<b && **y**;\n```\nafter";
        assert_eq!(
            render_markdown(src),
            "<pre><code class=\"language-rust\">let x = a&lt;b &amp;&amp; **y**;\n</code></pre>\n<p>after</p>\n"
        );
    }

    #[test]
    fn unclosed_fence_runs_to_end() {
        assert_eq!(
            render_markdown("```\nline"),
            "<pre><code>line\n</code></pre>\n"
        );
    }

    #[test]
    fn inline_code_bold_italic_and_links() {
        assert_eq!(
            render_inline("`a<b` **bold** *it* [x](https://e.com/?a=1&b=2)"),
            "<code>a&lt;b</code> <strong>bold</strong> <em>it</em> <a href=\"https://e.com/?a=1&amp;b=2\">x</a>"
        );
    }

    #[test]
    fn unsafe_schemes_stay_literal() {
        assert_eq!(
            render_inline("[x](javascript:alert(1))"),
            "[x](javascript:alert(1))"
        );
    }

    #[test]
    fn unmatched_markers_are_literal() {
        assert_eq!(render_inline("2 * 3 ** `open"), "2 * 3 ** `open");
    }

    #[test]
    fn wikilinks_render_display_text_and_skip_code() {
        let html = render_inline("See [[Project Plan|the plan]] and `[[Raw]]`.");
        assert_eq!(
            html,
            "See <a class=\"wikilink\" href=\"project%20plan.html\" data-target=\"Project Plan\">the plan</a> and <code>[[Raw]]</code>."
        );
        assert!(render_inline("[[Home]]").contains(">Home</a>"));
    }
}
