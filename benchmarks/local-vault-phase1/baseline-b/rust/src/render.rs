//! HTML renderer. All document text is escaped; only tags produced here are raw.

use crate::ast::{Block, Inline, WikiLink};
use crate::block::parse_document;
use crate::normalize::normalize_key;

/// Render Markdown source to an HTML fragment.
pub fn render_html(src: &str) -> String {
    render_blocks(&parse_document(src).blocks)
}

/// Render already-parsed blocks to HTML.
pub fn render_blocks(blocks: &[Block]) -> String {
    let mut out = String::new();
    for b in blocks {
        block(&mut out, b, false);
    }
    out
}

/// Escape `&`, `<`, `>` for text content.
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

/// Escape for a double-quoted attribute value.
pub fn escape_attr(s: &str) -> String {
    escape_html(s).replace('"', "&quot;")
}

/// GitHub-style heading slug: lowercase, alphanumerics kept, spaces/hyphens -> `-`.
pub fn slugify(s: &str) -> String {
    let mut out = String::new();
    for c in s.trim().chars() {
        if c.is_alphanumeric() || c == '_' {
            out.extend(c.to_lowercase());
        } else if c == ' ' || c == '-' {
            out.push('-');
        }
    }
    out
}

fn percent_encode_path(s: &str) -> String {
    let mut out = String::new();
    for &b in s.as_bytes() {
        if b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.' | b'~' | b'/') {
            out.push(b as char);
        } else {
            out.push_str(&format!("%{:02X}", b));
        }
    }
    out
}

fn safe_url(url: &str) -> String {
    let lower: String = url.trim().chars().filter(|c| !c.is_whitespace()).collect::<String>().to_lowercase();
    if lower.starts_with("javascript:") || lower.starts_with("vbscript:") || lower.starts_with("data:") {
        "#".to_string()
    } else {
        url.to_string()
    }
}

/// `href` used for a wiki-link: `<normalized-key>.html[#heading-slug]`.
pub fn wiki_href(w: &WikiLink) -> String {
    let anchor = w.heading.as_deref().map(|h| format!("#{}", slugify(h))).unwrap_or_default();
    if w.target.is_empty() {
        anchor
    } else {
        format!("{}.html{}", percent_encode_path(&normalize_key(&w.target)), anchor)
    }
}

fn block(out: &mut String, b: &Block, tight: bool) {
    match b {
        Block::Heading { level, content } => {
            out.push_str(&format!("<h{level}>"));
            inlines(out, content);
            out.push_str(&format!("</h{level}>\n"));
        }
        Block::Paragraph(content) => {
            if tight {
                inlines(out, content);
            } else {
                out.push_str("<p>");
                inlines(out, content);
                out.push_str("</p>\n");
            }
        }
        Block::CodeBlock { lang, body } => {
            match lang {
                Some(l) => out.push_str(&format!("<pre><code class=\"language-{}\">", escape_attr(l))),
                None => out.push_str("<pre><code>"),
            }
            out.push_str(&escape_html(body));
            out.push_str("</code></pre>\n");
        }
        Block::List { ordered, start, tight, items } => {
            if *ordered {
                if *start == 1 {
                    out.push_str("<ol>\n");
                } else {
                    out.push_str(&format!("<ol start=\"{start}\">\n"));
                }
            } else {
                out.push_str("<ul>\n");
            }
            for item in items {
                out.push_str("<li>");
                for (idx, child) in item.iter().enumerate() {
                    if *tight && matches!(child, Block::Paragraph(_)) {
                        block(out, child, true);
                        if idx + 1 < item.len() {
                            out.push('\n');
                        }
                    } else {
                        if idx == 0 {
                            out.push('\n');
                        }
                        block(out, child, false);
                    }
                }
                out.push_str("</li>\n");
            }
            out.push_str(if *ordered { "</ol>\n" } else { "</ul>\n" });
        }
        Block::ThematicBreak => out.push_str("<hr />\n"),
    }
}

fn inlines(out: &mut String, nodes: &[Inline]) {
    for n in nodes {
        match n {
            Inline::Text(t) => out.push_str(&escape_html(t)),
            Inline::Code(c) => {
                out.push_str("<code>");
                out.push_str(&escape_html(c));
                out.push_str("</code>");
            }
            Inline::Strong(c) => {
                out.push_str("<strong>");
                inlines(out, c);
                out.push_str("</strong>");
            }
            Inline::Emph(c) => {
                out.push_str("<em>");
                inlines(out, c);
                out.push_str("</em>");
            }
            Inline::Link { url, children } => {
                out.push_str(&format!("<a href=\"{}\">", escape_attr(&safe_url(url))));
                inlines(out, children);
                out.push_str("</a>");
            }
            Inline::WikiLink(w) => {
                let label = w.display.as_deref().unwrap_or(&w.raw_target);
                out.push_str(&format!(
                    "<a class=\"wikilink\" href=\"{}\" data-target=\"{}\">{}</a>",
                    escape_attr(&wiki_href(w)),
                    escape_attr(&normalize_key(&w.target)),
                    escape_html(label)
                ));
            }
            Inline::Tag(t) => {
                out.push_str(&format!(
                    "<span class=\"tag\" data-tag=\"{}\">#{}</span>",
                    escape_attr(&t.name.to_lowercase()),
                    escape_html(&t.name)
                ));
            }
            Inline::SoftBreak => out.push('\n'),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn headings_and_paragraphs() {
        assert_eq!(render_html("# Hi\n\nsome *text*\nmore"), "<h1>Hi</h1>\n<p>some <em>text</em>\nmore</p>\n");
        assert_eq!(render_html("###### six\n####### seven"), "<h6>six</h6>\n<p>####### seven</p>\n");
    }

    #[test]
    fn escapes_text_and_code() {
        assert_eq!(render_html("a < b & c > d"), "<p>a &lt; b &amp; c &gt; d</p>\n");
        assert_eq!(render_html("use `<div> & co`"), "<p>use <code>&lt;div&gt; &amp; co</code></p>\n");
        assert_eq!(
            render_html("```html\n<b>&</b>\n```"),
            "<pre><code class=\"language-html\">&lt;b&gt;&amp;&lt;/b&gt;\n</code></pre>\n"
        );
        assert_eq!(render_html("<script>alert(1)</script>"), "<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>\n");
    }

    #[test]
    fn lists() {
        assert_eq!(render_html("- a\n* b"), "<ul>\n<li>a</li>\n</ul>\n<ul>\n<li>b</li>\n</ul>\n");
        assert_eq!(render_html("- a\n- **b**"), "<ul>\n<li>a</li>\n<li><strong>b</strong></li>\n</ul>\n");
        assert_eq!(render_html("1. one\n2. two"), "<ol>\n<li>one</li>\n<li>two</li>\n</ol>\n");
        assert_eq!(render_html("3. three"), "<ol start=\"3\">\n<li>three</li>\n</ol>\n");
        assert_eq!(
            render_html("- a\n  - b\n- c"),
            "<ul>\n<li>a\n<ul>\n<li>b</li>\n</ul>\n</li>\n<li>c</li>\n</ul>\n"
        );
        assert_eq!(render_html("- a\n\n- b"), "<ul>\n<li>\n<p>a</p>\n</li>\n<li>\n<p>b</p>\n</li>\n</ul>\n");
    }

    #[test]
    fn links_and_unsafe_urls() {
        assert_eq!(
            render_html("[x & y](https://e.com/?a=1&b=\"2\")"),
            "<p><a href=\"https://e.com/?a=1&amp;b=&quot;2&quot;\">x &amp; y</a></p>\n"
        );
        assert_eq!(render_html("[x](javascript:alert(1))"), "<p><a href=\"#\">x</a></p>\n");
        assert_eq!(render_html("[not a link] (x)"), "<p>[not a link] (x)</p>\n");
    }

    #[test]
    fn wiki_links_and_tags() {
        assert_eq!(
            render_html("See [[My Note|the note]] and [[Other#Part B]] #Tag"),
            "<p>See <a class=\"wikilink\" href=\"my%20note.html\" data-target=\"my note\">the note</a> and \
<a class=\"wikilink\" href=\"other.html#part-b\" data-target=\"other\">Other#Part B</a> \
<span class=\"tag\" data-tag=\"tag\">#Tag</span></p>\n"
        );
        assert_eq!(
            render_html("`[[x]] #y`"),
            "<p><code>[[x]] #y</code></p>\n"
        );
    }

    #[test]
    fn hr_and_escapes() {
        assert_eq!(render_html("a\n\n---\n\\*b\\*"), "<p>a</p>\n<hr />\n<p>*b*</p>\n");
    }
}
