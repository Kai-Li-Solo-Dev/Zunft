//! md_core: pure CommonMark-subset Markdown -> HTML renderer.
//!
//! Layers (no I/O, no external crates):
//! - `escape_html`     : text escaper (`&`, `<`, `>`)
//! - `render_inline`   : code spans, `[[wikilinks]]`, `[links](url)`, `**bold**`, `*italic*`
//! - `render_markdown` : block state machine (ATX headings, fenced code, lists, paragraphs)

/// Escape `&`, `<`, `>` for HTML text content.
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

/// Escape for use inside a double-quoted attribute value.
fn escape_attr(s: &str) -> String {
    escape_html(s).replace('"', "&quot;")
}

/// Normalized note key used in `data-target` (mirrors `link_core::normalize_note_key`;
/// duplicated so this unit stays dependency-free).
fn normalize_key(s: &str) -> String {
    let mut t = s.trim().replace('\\', "/");
    while let Some(rest) = t.strip_prefix("./") {
        t = rest.to_string();
    }
    if t.to_lowercase().ends_with(".md") {
        t.truncate(t.len() - 3);
    }
    let parts: Vec<String> = t
        .split('/')
        .map(|p| p.split_whitespace().collect::<Vec<_>>().join(" ").to_lowercase())
        .collect();
    parts.join("/")
}

/// Strip a `#heading` / `^block` fragment from a wiki-link target.
fn strip_fragment(target: &str) -> &str {
    match target.find(|c| c == '#' || c == '^') {
        Some(i) if i > 0 => &target[..i],
        _ => target,
    }
}

fn find_seq(chars: &[char], from: usize, pat: &[char]) -> Option<usize> {
    if pat.is_empty() || chars.len() < pat.len() {
        return None;
    }
    (from..=chars.len() - pat.len()).find(|&i| &chars[i..i + pat.len()] == pat)
}

fn run_len(chars: &[char], i: usize, c: char) -> usize {
    chars[i..].iter().take_while(|&&x| x == c).count()
}

/// Try to parse a code span at `i` (a backtick). Returns (html, next index).
fn code_span(chars: &[char], i: usize) -> Option<(String, usize)> {
    let n = run_len(chars, i, '`');
    let mut j = i + n;
    while j < chars.len() {
        if chars[j] == '`' {
            let m = run_len(chars, j, '`');
            if m == n {
                let mut content: String = chars[i + n..j].iter().collect();
                content = content.replace('\n', " ");
                if content.len() >= 2
                    && content.starts_with(' ')
                    && content.ends_with(' ')
                    && !content.chars().all(|c| c == ' ')
                {
                    content = content[1..content.len() - 1].to_string();
                }
                return Some((format!("<code>{}</code>", escape_html(&content)), j + m));
            }
            j += m;
        } else {
            j += 1;
        }
    }
    None
}

fn wiki_link(chars: &[char], i: usize) -> Option<(String, usize)> {
    let close = find_seq(chars, i + 2, &[']', ']'])?;
    let inner: String = chars[i + 2..close].iter().collect();
    if inner.contains('\n') || inner.contains('[') {
        return None;
    }
    let (target, display) = match inner.find('|') {
        Some(p) => (inner[..p].trim(), inner[p + 1..].trim()),
        None => (inner.trim(), inner.trim()),
    };
    if target.is_empty() {
        return None;
    }
    let display = if display.is_empty() { target } else { display };
    let html = format!(
        "<a class=\"wikilink\" data-target=\"{}\">{}</a>",
        escape_attr(&normalize_key(strip_fragment(target))),
        escape_html(display)
    );
    Some((html, close + 2))
}

fn std_link(chars: &[char], i: usize) -> Option<(String, usize)> {
    // find matching ']' respecting nesting
    let mut depth = 0usize;
    let mut j = i;
    let close = loop {
        if j >= chars.len() {
            return None;
        }
        match chars[j] {
            '\\' => j += 1,
            '[' => depth += 1,
            ']' => {
                depth -= 1;
                if depth == 0 {
                    break j;
                }
            }
            _ => {}
        }
        j += 1;
    };
    if chars.get(close + 1) != Some(&'(') {
        return None;
    }
    let mut k = close + 2;
    let mut paren = 1usize;
    while k < chars.len() {
        match chars[k] {
            '(' => paren += 1,
            ')' => {
                paren -= 1;
                if paren == 0 {
                    break;
                }
            }
            '\n' => return None,
            _ => {}
        }
        k += 1;
    }
    if k >= chars.len() {
        return None;
    }
    let text: String = chars[i + 1..close].iter().collect();
    let url: String = chars[close + 2..k].iter().collect();
    let url = url.trim().trim_start_matches('<').trim_end_matches('>');
    Some((
        format!("<a href=\"{}\">{}</a>", escape_attr(url), render_inline(&text)),
        k + 1,
    ))
}

fn strong(chars: &[char], i: usize) -> Option<(String, usize)> {
    if chars.get(i + 2).map_or(true, |c| c.is_whitespace()) {
        return None;
    }
    let mut j = i + 3;
    while let Some(p) = find_seq(chars, j, &['*', '*']) {
        // shift to the end of a longer run of '*' (e.g. `***x***`)
        let run = run_len(chars, p, '*');
        let p = p + run - 2;
        if !chars[p - 1].is_whitespace() {
            let inner: String = chars[i + 2..p].iter().collect();
            return Some((format!("<strong>{}</strong>", render_inline(&inner)), p + 2));
        }
        j = p + 2;
    }
    None
}

fn emphasis(chars: &[char], i: usize) -> Option<(String, usize)> {
    if chars.get(i + 1).map_or(true, |c| c.is_whitespace() || *c == '*') {
        return None;
    }
    let mut j = i + 2;
    while j < chars.len() {
        if chars[j] == '*' && !chars[j - 1].is_whitespace() {
            let inner: String = chars[i + 1..j].iter().collect();
            return Some((format!("<em>{}</em>", render_inline(&inner)), j + 1));
        }
        if chars[j] == '`' {
            // don't let emphasis close inside a code span
            if let Some((_, next)) = code_span(chars, j) {
                j = next;
                continue;
            }
        }
        j += 1;
    }
    None
}

/// Render inline Markdown (a paragraph / heading / list-item body) to HTML.
pub fn render_inline(text: &str) -> String {
    let chars: Vec<char> = text.chars().collect();
    let mut out = String::new();
    let mut i = 0;
    while i < chars.len() {
        let c = chars[i];
        let parsed = match c {
            '\\' if chars.get(i + 1).map_or(false, |n| n.is_ascii_punctuation()) => {
                out.push_str(&escape_html(&chars[i + 1].to_string()));
                i += 2;
                continue;
            }
            '`' => code_span(&chars, i).or_else(|| {
                let n = run_len(&chars, i, '`');
                Some(("`".repeat(n), i + n))
            }),
            '[' if chars.get(i + 1) == Some(&'[') => wiki_link(&chars, i).or_else(|| std_link(&chars, i)),
            '[' => std_link(&chars, i),
            '*' if chars.get(i + 1) == Some(&'*') => strong(&chars, i).or_else(|| emphasis(&chars, i)),
            '*' => emphasis(&chars, i),
            _ => None,
        };
        match parsed {
            Some((html, next)) => {
                out.push_str(&html);
                i = next;
            }
            None => {
                out.push_str(&escape_html(&c.to_string()));
                i += 1;
            }
        }
    }
    out
}

// ---------------------------------------------------------------- blocks

#[derive(Debug, PartialEq)]
enum ListKind {
    Bullet,
    Ordered,
}

fn atx_heading(line: &str) -> Option<(usize, &str)> {
    let t = line.trim_start_matches(' ');
    if line.len() - t.len() > 3 {
        return None;
    }
    let level = t.chars().take_while(|&c| c == '#').count();
    if level == 0 || level > 6 {
        return None;
    }
    let rest = &t[level..];
    if !(rest.is_empty() || rest.starts_with(' ') || rest.starts_with('\t')) {
        return None;
    }
    let mut content = rest.trim();
    // optional closing sequence of '#'
    let stripped = content.trim_end_matches('#');
    if stripped.is_empty() {
        content = "";
    } else if stripped.len() != content.len() && stripped.ends_with(' ') {
        content = stripped.trim_end();
    }
    Some((level, content))
}

/// Returns (fence char, fence length, info string).
fn fence_open(line: &str) -> Option<(char, usize, String)> {
    let t = line.trim_start_matches(' ');
    if line.len() - t.len() > 3 {
        return None;
    }
    let c = t.chars().next()?;
    if c != '`' && c != '~' {
        return None;
    }
    let n = t.chars().take_while(|&x| x == c).count();
    if n < 3 {
        return None;
    }
    let info = t[n..].trim();
    if c == '`' && info.contains('`') {
        return None;
    }
    Some((c, n, info.to_string()))
}

fn fence_close(line: &str, c: char, n: usize) -> bool {
    let t = line.trim_start_matches(' ');
    if line.len() - t.len() > 3 {
        return false;
    }
    let m = t.chars().take_while(|&x| x == c).count();
    m >= n && t[m..].trim().is_empty()
}

/// Returns (kind, start number, item text).
fn list_item(line: &str) -> Option<(ListKind, u64, &str)> {
    let t = line.trim_start_matches(' ');
    if line.len() - t.len() > 3 {
        return None;
    }
    for marker in ["- ", "* ", "+ "] {
        if let Some(rest) = t.strip_prefix(marker) {
            return Some((ListKind::Bullet, 0, rest.trim()));
        }
    }
    if t == "-" || t == "*" {
        return Some((ListKind::Bullet, 0, ""));
    }
    let digits = t.chars().take_while(|c| c.is_ascii_digit()).count();
    if digits > 0 && digits <= 9 {
        let rest = &t[digits..];
        if rest.starts_with(". ") || rest.starts_with(") ") {
            let n: u64 = t[..digits].parse().ok()?;
            return Some((ListKind::Ordered, n, rest[2..].trim()));
        }
    }
    None
}

/// Render a Markdown document (CommonMark subset) to HTML. Blocks are joined by `\n`.
pub fn render_markdown(src: &str) -> String {
    let src = src.replace("\r\n", "\n");
    let lines: Vec<&str> = src.split('\n').collect();
    let mut blocks: Vec<String> = Vec::new();
    let mut para: Vec<&str> = Vec::new();
    let mut i = 0;

    fn flush_para(para: &mut Vec<&str>, blocks: &mut Vec<String>) {
        if !para.is_empty() {
            let text = para.iter().map(|l| l.trim()).collect::<Vec<_>>().join("\n");
            blocks.push(format!("<p>{}</p>", render_inline(&text)));
            para.clear();
        }
    }

    while i < lines.len() {
        let line = lines[i];
        if line.trim().is_empty() {
            flush_para(&mut para, &mut blocks);
            i += 1;
            continue;
        }
        if let Some((fc, fnl, info)) = fence_open(line) {
            flush_para(&mut para, &mut blocks);
            let mut body = String::new();
            i += 1;
            while i < lines.len() && !fence_close(lines[i], fc, fnl) {
                body.push_str(lines[i]);
                body.push('\n');
                i += 1;
            }
            i += 1; // skip closing fence (or run past end if unclosed)
            let lang = info.split_whitespace().next().unwrap_or("");
            let open = if lang.is_empty() {
                "<pre><code>".to_string()
            } else {
                format!("<pre><code class=\"language-{}\">", escape_attr(lang))
            };
            blocks.push(format!("{}{}</code></pre>", open, escape_html(&body)));
            continue;
        }
        if let Some((level, content)) = atx_heading(line) {
            flush_para(&mut para, &mut blocks);
            blocks.push(format!("<h{0}>{1}</h{0}>", level, render_inline(content)));
            i += 1;
            continue;
        }
        if let Some((kind, start, _)) = list_item(line) {
            // An ordered list may only interrupt a paragraph when it starts at 1.
            if para.is_empty() || kind == ListKind::Bullet || start == 1 {
                flush_para(&mut para, &mut blocks);
                let mut items: Vec<String> = Vec::new();
                while i < lines.len() {
                    match list_item(lines[i]) {
                        Some((k, _, text)) if k == kind => {
                            items.push(text.to_string());
                            i += 1;
                        }
                        _ => {
                            // lazy continuation line of the previous item
                            let l = lines[i];
                            let cont = !l.trim().is_empty()
                                && l.starts_with("  ")
                                && fence_open(l).is_none()
                                && atx_heading(l).is_none();
                            if cont && !items.is_empty() {
                                let last = items.last_mut().unwrap();
                                last.push('\n');
                                last.push_str(l.trim());
                                i += 1;
                            } else {
                                break;
                            }
                        }
                    }
                }
                let tag = if kind == ListKind::Bullet { "ul" } else { "ol" };
                let open = if kind == ListKind::Ordered && start != 1 {
                    format!("<ol start=\"{}\">", start)
                } else {
                    format!("<{}>", tag)
                };
                let mut html = open;
                html.push('\n');
                for it in items {
                    html.push_str(&format!("<li>{}</li>\n", render_inline(&it)));
                }
                html.push_str(&format!("</{}>", tag));
                blocks.push(html);
                continue;
            }
        }
        para.push(line);
        i += 1;
    }
    flush_para(&mut para, &mut blocks);
    blocks.join("\n")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn escapes_html() {
        assert_eq!(escape_html("a & <b> \"q\""), "a &amp; &lt;b&gt; \"q\"");
    }

    #[test]
    fn seam_home_note() {
        let src = "# Home\nSee [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```";
        assert_eq!(
            render_markdown(src),
            "<h1>Home</h1>\n<p>See <a class=\"wikilink\" data-target=\"project alpha\">Alpha</a> #index</p>\n<pre><code>[[Ignored]] #nope\n</code></pre>"
        );
    }

    #[test]
    fn seam_project_note() {
        assert_eq!(
            render_markdown("# Project Alpha\nDetails & **bold**"),
            "<h1>Project Alpha</h1>\n<p>Details &amp; <strong>bold</strong></p>"
        );
    }

    #[test]
    fn headings_all_levels() {
        for n in 1..=6 {
            let src = format!("{} T", "#".repeat(n));
            assert_eq!(render_markdown(&src), format!("<h{0}>T</h{0}>", n));
        }
        assert_eq!(render_markdown("####### x"), "<p>####### x</p>");
        assert_eq!(render_markdown("#nospace"), "<p>#nospace</p>");
        assert_eq!(render_markdown("## Closed ##"), "<h2>Closed</h2>");
    }

    #[test]
    fn paragraphs_split_on_blank_lines() {
        assert_eq!(render_markdown("a\nb\n\nc"), "<p>a\nb</p>\n<p>c</p>");
    }

    #[test]
    fn unordered_lists() {
        assert_eq!(
            render_markdown("- one\n* two\n- **three**"),
            "<ul>\n<li>one</li>\n<li>two</li>\n<li><strong>three</strong></li>\n</ul>"
        );
    }

    #[test]
    fn ordered_lists() {
        assert_eq!(render_markdown("1. a\n2. b"), "<ol>\n<li>a</li>\n<li>b</li>\n</ol>");
        assert_eq!(render_markdown("3. c"), "<ol start=\"3\">\n<li>c</li>\n</ol>");
    }

    #[test]
    fn fenced_code_with_lang_escapes_body() {
        assert_eq!(
            render_markdown("```rust\nif a < b && c > d {}\n**no**\n```"),
            "<pre><code class=\"language-rust\">if a &lt; b &amp;&amp; c &gt; d {}\n**no**\n</code></pre>"
        );
    }

    #[test]
    fn unclosed_fence_runs_to_end() {
        assert_eq!(render_markdown("```\nx"), "<pre><code>x\n</code></pre>");
    }

    #[test]
    fn inline_code_escaped_and_literal() {
        assert_eq!(render_inline("use `<a> & **b**` now"), "use <code>&lt;a&gt; &amp; **b**</code> now");
        assert_eq!(render_inline("`` a`b ``"), "<code>a`b</code>");
        assert_eq!(render_inline("lone ` tick"), "lone ` tick");
    }

    #[test]
    fn bold_italic() {
        assert_eq!(render_inline("**b** and *i*"), "<strong>b</strong> and <em>i</em>");
        assert_eq!(render_inline("***x***"), "<strong><em>x</em></strong>");
        assert_eq!(render_inline("a * b * c"), "a * b * c");
        assert_eq!(render_inline("**unclosed"), "**unclosed");
    }

    #[test]
    fn standard_links() {
        assert_eq!(
            render_inline("[the *site*](https://x.io/?a=1&b=\"2\")"),
            "<a href=\"https://x.io/?a=1&amp;b=&quot;2&quot;\">the <em>site</em></a>"
        );
        assert_eq!(render_inline("[no link]"), "[no link]");
    }

    #[test]
    fn wikilinks_render() {
        assert_eq!(
            render_inline("[[My  Note]]"),
            "<a class=\"wikilink\" data-target=\"my note\">My  Note</a>"
        );
        assert_eq!(
            render_inline("[[Note#Intro|see <here>]]"),
            "<a class=\"wikilink\" data-target=\"note\">see &lt;here&gt;</a>"
        );
        assert_eq!(render_inline("`[[Code]]`"), "<code>[[Code]]</code>");
        assert_eq!(render_inline("[[]]"), "[[]]");
    }

    #[test]
    fn raw_html_is_escaped() {
        assert_eq!(render_markdown("<script>x</script>"), "<p>&lt;script&gt;x&lt;/script&gt;</p>");
    }

    #[test]
    fn backslash_escapes() {
        assert_eq!(render_inline("\\*not em\\*"), "*not em*");
    }

    #[test]
    fn heading_interrupts_paragraph_and_list() {
        assert_eq!(
            render_markdown("text\n- a\n# H"),
            "<p>text</p>\n<ul>\n<li>a</li>\n</ul>\n<h1>H</h1>"
        );
    }
}
