//! link_core: pure, code-aware wiki-link / tag extractor and safe rename rewriter.
//!
//! The scanner first splits a note body into *text* and *code* regions (fenced code
//! blocks and inline code spans). Only text regions are inspected for `[[...]]` and
//! `#tag` tokens, and only text regions are ever rewritten.

/// A wiki-link occurrence.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiLink {
    /// Raw target as written (may include a `#heading` fragment).
    pub target: String,
    /// `normalize_note_key(target without fragment)`.
    pub normalized: String,
    /// Alias text if present, otherwise the raw target.
    pub display: String,
}

/// Result of `extract_links_and_tags`.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct LinksAndTags {
    /// All wiki-link occurrences in document order (not deduplicated).
    pub links: Vec<WikiLink>,
    /// Lowercased tags without `#`, deduplicated, in order of first appearance.
    pub tags: Vec<String>,
}

/// Normalize a note title or relative path into a case-insensitive lookup key:
/// trims, `\` -> `/`, drops leading `./` and a trailing `.md`, collapses inner
/// whitespace and lowercases. `"  Projects\\My   Note.MD "` -> `"projects/my note"`.
pub fn normalize_note_key(s: &str) -> String {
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

/// Split `target` into (note part, fragment incl. leading `#`/`^`).
fn split_fragment(target: &str) -> (&str, &str) {
    match target.find(|c| c == '#' || c == '^') {
        Some(i) if i > 0 => (&target[..i], &target[i..]),
        _ => (target, ""),
    }
}

// ---------------------------------------------------------------- code-aware scanner

/// Byte ranges of `src` that are *code* (fenced blocks incl. fence lines, inline spans).
fn code_ranges(src: &str) -> Vec<(usize, usize)> {
    let mut ranges = Vec::new();
    let mut fence: Option<(u8, usize, usize)> = None; // (char, len, start offset)
    let mut text_start = 0usize; // start of current non-fenced text region
    let mut pos = 0usize;
    let mut text_regions: Vec<(usize, usize)> = Vec::new();

    for line in src.split_inclusive('\n') {
        let start = pos;
        pos += line.len();
        let trimmed = line.trim_end_matches(['\n', '\r']);
        let indent = trimmed.len() - trimmed.trim_start_matches(' ').len();
        let t = trimmed.trim_start_matches(' ');
        let fc = t.as_bytes().first().copied();
        let run = fc
            .filter(|c| *c == b'`' || *c == b'~')
            .map(|c| t.bytes().take_while(|b| *b == c).count())
            .unwrap_or(0);
        match fence {
            None => {
                if indent <= 3 && run >= 3 && !(fc == Some(b'`') && t[run..].contains('`')) {
                    text_regions.push((text_start, start));
                    fence = Some((fc.unwrap(), run, start));
                }
            }
            Some((c, n, fstart)) => {
                if indent <= 3 && fc == Some(c) && run >= n && t[run..].trim().is_empty() {
                    ranges.push((fstart, pos));
                    fence = None;
                    text_start = pos;
                }
            }
        }
    }
    match fence {
        Some((_, _, fstart)) => ranges.push((fstart, src.len())),
        None => text_regions.push((text_start, src.len())),
    }

    // inline code spans inside text regions (may span lines, not blank lines)
    let b = src.as_bytes();
    for (s, e) in text_regions {
        let mut i = s;
        while i < e {
            if b[i] == b'`' {
                let n = b[i..e].iter().take_while(|&&x| x == b'`').count();
                let mut j = i + n;
                let mut found = None;
                while j < e {
                    if b[j] == b'`' {
                        let m = b[j..e].iter().take_while(|&&x| x == b'`').count();
                        if m == n {
                            found = Some(j + m);
                            break;
                        }
                        j += m;
                    } else if b[j] == b'\n' && src[j + 1..e].starts_with('\n') {
                        break; // paragraph break ends the search
                    } else {
                        j += 1;
                    }
                }
                match found {
                    Some(end) => {
                        ranges.push((i, end));
                        i = end;
                    }
                    None => i += n,
                }
            } else {
                i += 1;
            }
        }
    }
    ranges.sort();
    ranges
}

/// Text (non-code) byte ranges of `src`, in order.
fn text_ranges(src: &str) -> Vec<(usize, usize)> {
    let mut out = Vec::new();
    let mut cur = 0;
    for (s, e) in code_ranges(src) {
        if s > cur {
            out.push((cur, s));
        }
        cur = cur.max(e);
    }
    if cur < src.len() {
        out.push((cur, src.len()));
    }
    out
}

/// A raw wiki-link span inside a text region.
struct Span {
    start: usize,
    end: usize,
    target: String,
    alias: Option<String>,
}

fn scan_wikilinks(src: &str, s: usize, e: usize) -> Vec<Span> {
    let mut spans = Vec::new();
    let seg = &src[s..e];
    let mut i = 0;
    while let Some(off) = seg[i..].find("[[") {
        let open = i + off;
        let Some(close_off) = seg[open + 2..].find("]]") else { break };
        let close = open + 2 + close_off;
        let inner = &seg[open + 2..close];
        if inner.contains('\n') || inner.contains('[') {
            i = open + 1;
            continue;
        }
        let (target, alias) = match inner.find('|') {
            Some(p) => (inner[..p].trim(), Some(inner[p + 1..].trim().to_string())),
            None => (inner.trim(), None),
        };
        if target.is_empty() {
            i = close + 2;
            continue;
        }
        spans.push(Span {
            start: s + open,
            end: s + close + 2,
            target: target.to_string(),
            alias: alias.filter(|a| !a.is_empty()),
        });
        i = close + 2;
    }
    spans
}

fn is_tag_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_' || c == '-' || c == '/'
}

fn scan_tags(text: &str, tags: &mut Vec<String>) {
    let chars: Vec<char> = text.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == '#' && (i == 0 || chars[i - 1].is_whitespace() || chars[i - 1] == '(') {
            let mut j = i + 1;
            while j < chars.len() && is_tag_char(chars[j]) {
                j += 1;
            }
            let tag: String = chars[i + 1..j].iter().collect();
            let tag = tag.trim_end_matches('/').to_lowercase();
            if !tag.is_empty() && !tag.chars().all(|c| c.is_ascii_digit()) && !tags.contains(&tag) {
                tags.push(tag);
            }
            i = j.max(i + 1);
        } else {
            i += 1;
        }
    }
}

/// Extract wiki-links and `#tags`, ignoring fenced code blocks and inline code spans.
pub fn extract_links_and_tags(src: &str) -> LinksAndTags {
    let mut out = LinksAndTags::default();
    for (s, e) in text_ranges(src) {
        let spans = scan_wikilinks(src, s, e);
        let mut cur = s;
        for sp in &spans {
            scan_tags(&src[cur..sp.start], &mut out.tags);
            cur = sp.end;
            let (note, _) = split_fragment(&sp.target);
            out.links.push(WikiLink {
                target: sp.target.clone(),
                normalized: normalize_note_key(note),
                display: sp.alias.clone().unwrap_or_else(|| sp.target.clone()),
            });
        }
        scan_tags(&src[cur..e], &mut out.tags);
    }
    out
}

/// Rewrite `[[old_title]]`, `[[old_title|alias]]` and `[[old_title#frag...]]` to point at
/// `new_title` (case-insensitive, normalized match). Aliases and fragments are preserved;
/// code blocks and inline code are untouched. Returns (new body, number of rewrites).
pub fn rewrite_renamed_links(src: &str, old_title: &str, new_title: &str) -> (String, usize) {
    let old_key = normalize_note_key(old_title);
    let new_title = new_title.trim();
    let mut out = String::with_capacity(src.len());
    let mut cur = 0;
    let mut count = 0;
    for (s, e) in text_ranges(src) {
        for sp in scan_wikilinks(src, s, e) {
            let (note, frag) = split_fragment(&sp.target);
            if normalize_note_key(note) != old_key {
                continue;
            }
            out.push_str(&src[cur..sp.start]);
            out.push_str("[[");
            out.push_str(new_title);
            out.push_str(frag);
            if let Some(a) = &sp.alias {
                out.push('|');
                out.push_str(a);
            }
            out.push_str("]]");
            cur = sp.end;
            count += 1;
        }
    }
    out.push_str(&src[cur..]);
    (out, count)
}

#[cfg(test)]
mod tests {
    use super::*;

    const HOME: &str = "# Home\nSee [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```";

    #[test]
    fn normalize() {
        assert_eq!(normalize_note_key("  Projects\\My   Note.MD "), "projects/my note");
        assert_eq!(normalize_note_key("./Home.md"), "home");
        assert_eq!(normalize_note_key("Project Alpha"), "project alpha");
    }

    #[test]
    fn seam_extract_home() {
        let r = extract_links_and_tags(HOME);
        assert_eq!(
            r.links,
            vec![WikiLink {
                target: "Project Alpha".into(),
                normalized: "project alpha".into(),
                display: "Alpha".into()
            }]
        );
        assert_eq!(r.tags, vec!["index".to_string()]);
    }

    #[test]
    fn seam_rename_home() {
        let (body, n) = rewrite_renamed_links(HOME, "Project Alpha", "Beta");
        assert_eq!(n, 1);
        assert_eq!(body, "# Home\nSee [[Beta|Alpha]] #index\n```\n[[Ignored]] #nope\n```");
    }

    #[test]
    fn ignores_inline_code_and_tilde_fences() {
        let src = "a `[[NoLink]] #notag` b ``x [[No2]] ` y`` [[Yes]]\n~~~\n[[No3]] #no3\n~~~\n#yes2";
        let r = extract_links_and_tags(src);
        let targets: Vec<_> = r.links.iter().map(|l| l.target.as_str()).collect();
        assert_eq!(targets, vec!["Yes"]);
        assert_eq!(r.tags, vec!["yes2"]);
    }

    #[test]
    fn unclosed_fence_is_code_to_end() {
        let r = extract_links_and_tags("[[A]]\n```\n[[B]] #b");
        assert_eq!(r.links.len(), 1);
        assert!(r.tags.is_empty());
    }

    #[test]
    fn tag_rules() {
        let r = extract_links_and_tags("# Heading\n#One #one #2024 a#b (#nested/tag/) x #ünï");
        assert_eq!(r.tags, vec!["one", "nested/tag", "ünï"]);
    }

    #[test]
    fn fragment_and_display() {
        let r = extract_links_and_tags("[[ Some  Note#Intro ]] and [[x|]]");
        assert_eq!(r.links[0].target, "Some  Note#Intro");
        assert_eq!(r.links[0].normalized, "some note");
        assert_eq!(r.links[0].display, "Some  Note#Intro");
        assert_eq!(r.links[1].display, "x");
    }

    #[test]
    fn wikilink_fragment_not_a_tag() {
        let r = extract_links_and_tags("[[Note #frag]]");
        assert!(r.tags.is_empty());
    }

    #[test]
    fn rename_case_insensitive_preserves_alias_fragment_and_code() {
        let src = "[[old note]] [[OLD  Note|keep]] [[Old Note#Sec|a]] [[Other]] `[[Old Note]]`\n```\n[[Old Note]]\n```\n";
        let (body, n) = rewrite_renamed_links(src, "Old Note", "New Name");
        assert_eq!(n, 3);
        assert_eq!(
            body,
            "[[New Name]] [[New Name|keep]] [[New Name#Sec|a]] [[Other]] `[[Old Note]]`\n```\n[[Old Note]]\n```\n"
        );
    }

    #[test]
    fn rename_no_match_is_identity() {
        let (body, n) = rewrite_renamed_links(HOME, "Nope", "X");
        assert_eq!(n, 0);
        assert_eq!(body, HOME);
    }

    #[test]
    fn multibyte_safe() {
        let src = "café `ü [[x]]` [[Ünïcode|ü]] #über";
        let r = extract_links_and_tags(src);
        assert_eq!(r.links.len(), 1);
        assert_eq!(r.links[0].normalized, "ünïcode");
        assert_eq!(r.tags, vec!["über"]);
        let (b, n) = rewrite_renamed_links(src, "ünïcode", "Neu");
        assert_eq!((b.as_str(), n), ("café `ü [[x]]` [[Neu|ü]] #über", 1));
    }
}
