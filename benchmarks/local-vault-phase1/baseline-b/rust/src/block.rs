//! Block-level parser for the supported CommonMark subset:
//! ATX headings, paragraphs, bullet/ordered lists (nestable), fenced code
//! blocks, thematic breaks. A leading YAML front-matter block is skipped.

use crate::ast::Block;
use crate::inline::{parse_inlines, SourceMap};

/// One source line (without its line terminator) and its byte offset.
#[derive(Debug, Clone, Copy)]
pub(crate) struct Line<'a> {
    pub off: usize,
    pub text: &'a str,
}

impl<'a> Line<'a> {
    fn from(self, byte: usize) -> Line<'a> {
        Line { off: self.off + byte, text: &self.text[byte..] }
    }
}

/// A parsed document.
#[derive(Debug, Clone, PartialEq)]
pub struct Document {
    pub blocks: Vec<Block>,
}

/// Parse a Markdown document into blocks (pure, no I/O).
pub fn parse_document(src: &str) -> Document {
    let mut lines = split_lines(src);
    let skip = front_matter_len(&lines);
    lines.drain(..skip);
    Document { blocks: parse_blocks(&lines) }
}

fn split_lines(src: &str) -> Vec<Line<'_>> {
    let mut out = Vec::new();
    let mut start = 0;
    for (i, b) in src.bytes().enumerate() {
        if b == b'\n' {
            out.push(Line { off: start, text: src[start..i].strip_suffix('\r').unwrap_or(&src[start..i]) });
            start = i + 1;
        }
    }
    if start < src.len() {
        out.push(Line { off: start, text: src[start..].strip_suffix('\r').unwrap_or(&src[start..]) });
    }
    out
}

/// Number of lines taken by a YAML front-matter block (`---` ... `---`) at the very top.
fn front_matter_len(lines: &[Line]) -> usize {
    if lines.first().map(|l| l.text.trim_end()) != Some("---") {
        return 0;
    }
    for (i, l) in lines.iter().enumerate().skip(1) {
        let t = l.text.trim_end();
        if t == "---" || t == "..." {
            return i + 1;
        }
    }
    0
}

fn is_blank(s: &str) -> bool {
    s.trim().is_empty()
}

/// Leading whitespace as (columns, bytes). Tabs advance to the next multiple of 4.
fn leading_ws(s: &str) -> (usize, usize) {
    let mut cols = 0;
    let mut bytes = 0;
    for b in s.bytes() {
        match b {
            b' ' => cols += 1,
            b'\t' => cols += 4 - cols % 4,
            _ => break,
        }
        bytes += 1;
    }
    (cols, bytes)
}

/// Remove up to `n` columns of leading whitespace.
fn strip_cols(line: Line, n: usize) -> Line {
    let mut cols = 0;
    let mut bytes = 0;
    for b in line.text.bytes() {
        if cols >= n {
            break;
        }
        match b {
            b' ' => cols += 1,
            b'\t' => cols += 4 - cols % 4,
            _ => break,
        }
        bytes += 1;
    }
    line.from(bytes)
}

fn strip_leading(line: Line) -> Line {
    let (_, b) = leading_ws(line.text);
    let l = line.from(b);
    Line { off: l.off, text: l.text.trim_end() }
}

struct Fence {
    ch: u8,
    len: usize,
    indent: usize,
    lang: Option<String>,
}

fn fence_open(text: &str) -> Option<Fence> {
    let (cols, b) = leading_ws(text);
    if cols > 3 {
        return None;
    }
    let rest = &text[b..];
    let ch = *rest.as_bytes().first()?;
    if ch != b'`' && ch != b'~' {
        return None;
    }
    let n = rest.bytes().take_while(|&c| c == ch).count();
    if n < 3 {
        return None;
    }
    let info = rest[n..].trim();
    if ch == b'`' && info.contains('`') {
        return None;
    }
    Some(Fence { ch, len: n, indent: cols, lang: info.split_whitespace().next().map(str::to_string) })
}

fn fence_close(text: &str, f: &Fence) -> bool {
    let (cols, b) = leading_ws(text);
    if cols > 3 {
        return false;
    }
    let rest = &text[b..];
    let n = rest.bytes().take_while(|&c| c == f.ch).count();
    n >= f.len && rest[n..].trim().is_empty()
}

/// ATX heading: returns level and the content line (closing `#`s removed).
fn heading(line: Line) -> Option<(u8, Line)> {
    let (cols, b) = leading_ws(line.text);
    if cols > 3 {
        return None;
    }
    let rest = &line.text[b..];
    let n = rest.bytes().take_while(|&c| c == b'#').count();
    if n == 0 || n > 6 {
        return None;
    }
    let after = &rest[n..];
    if !after.is_empty() && !after.starts_with(' ') && !after.starts_with('\t') {
        return None;
    }
    let content_start = b + n + (after.len() - after.trim_start().len());
    let mut content = line.text[content_start..].trim_end();
    let without = content.trim_end_matches('#');
    if without.len() < content.len() && (without.is_empty() || without.ends_with(' ') || without.ends_with('\t')) {
        content = without.trim_end();
    }
    Some((n as u8, Line { off: line.off + content_start, text: content }))
}

fn is_thematic_break(text: &str) -> bool {
    let (cols, b) = leading_ws(text);
    if cols > 3 {
        return false;
    }
    let rest = text[b..].trim_end();
    let Some(c) = rest.chars().next() else { return false };
    if c != '-' && c != '*' && c != '_' {
        return false;
    }
    let mut count = 0;
    for ch in rest.chars() {
        if ch == c {
            count += 1;
        } else if ch != ' ' && ch != '\t' {
            return false;
        }
    }
    count >= 3
}

#[derive(Debug, Clone, Copy)]
struct Marker {
    ordered: bool,
    start: u64,
    delim: u8,
    /// Byte offset in the line where item content starts.
    content_byte: usize,
    /// Columns a continuation line must be indented to belong to the item.
    width: usize,
    empty: bool,
}

fn list_marker(text: &str) -> Option<Marker> {
    let (cols, b) = leading_ws(text);
    if cols > 3 {
        return None;
    }
    let rest = &text[b..];
    let bytes = rest.as_bytes();
    let (ordered, start, delim, mlen) = match bytes.first()? {
        b'-' | b'*' | b'+' => (false, 0, bytes[0], 1),
        b'0'..=b'9' => {
            let digits = bytes.iter().take_while(|c| c.is_ascii_digit()).count();
            if digits > 9 {
                return None;
            }
            let d = *bytes.get(digits)?;
            if d != b'.' && d != b')' {
                return None;
            }
            (true, rest[..digits].parse::<u64>().ok()?, d, digits + 1)
        }
        _ => return None,
    };
    let after = &rest[mlen..];
    if !after.is_empty() && !after.starts_with(' ') && !after.starts_with('\t') {
        return None;
    }
    let spaces = after.bytes().take_while(|&c| c == b' ' || c == b'\t').count();
    let (content_byte, width, empty) = if after.trim().is_empty() {
        (b + mlen + after.len(), cols + mlen + 1, true)
    } else if spaces > 4 {
        (b + mlen + 1, cols + mlen + 1, false)
    } else {
        (b + mlen + spaces, cols + mlen + spaces, false)
    };
    Some(Marker { ordered, start, delim, content_byte, width, empty })
}

fn same_list_type(a: &Marker, b: &Marker) -> bool {
    a.ordered == b.ordered && a.delim == b.delim
}

/// Whether a line may interrupt a paragraph as the start of another block.
fn interrupts_paragraph(line: Line) -> bool {
    if fence_open(line.text).is_some() || heading(line).is_some() || is_thematic_break(line.text) {
        return true;
    }
    matches!(list_marker(line.text), Some(m) if !m.empty && (!m.ordered || m.start == 1))
}

fn inline_from_lines(lines: &[Line]) -> Vec<crate::ast::Inline> {
    let mut text = String::new();
    let mut map = SourceMap::default();
    for (i, l) in lines.iter().enumerate() {
        if i > 0 {
            text.push('\n');
        }
        map.push(text.len(), l.off, l.text.len());
        text.push_str(l.text);
    }
    parse_inlines(&text, &map)
}

pub(crate) fn parse_blocks(lines: &[Line]) -> Vec<Block> {
    let mut blocks = Vec::new();
    let mut i = 0;
    while i < lines.len() {
        let line = lines[i];
        if is_blank(line.text) {
            i += 1;
            continue;
        }
        if let Some(f) = fence_open(line.text) {
            let mut body = String::new();
            let mut j = i + 1;
            while j < lines.len() {
                if fence_close(lines[j].text, &f) {
                    j += 1;
                    break;
                }
                body.push_str(strip_cols(lines[j], f.indent).text);
                body.push('\n');
                j += 1;
            }
            blocks.push(Block::CodeBlock { lang: f.lang, body });
            i = j;
            continue;
        }
        if let Some((level, content)) = heading(line) {
            blocks.push(Block::Heading { level, content: inline_from_lines(&[content]) });
            i += 1;
            continue;
        }
        if is_thematic_break(line.text) {
            blocks.push(Block::ThematicBreak);
            i += 1;
            continue;
        }
        if let Some(m) = list_marker(line.text) {
            let (block, next) = parse_list(lines, i, m);
            blocks.push(block);
            i = next;
            continue;
        }
        let mut para = vec![strip_leading(line)];
        let mut j = i + 1;
        while j < lines.len() && !is_blank(lines[j].text) && !interrupts_paragraph(lines[j]) {
            para.push(strip_leading(lines[j]));
            j += 1;
        }
        blocks.push(Block::Paragraph(inline_from_lines(&para)));
        i = j;
    }
    blocks
}

fn parse_list(lines: &[Line], mut i: usize, first: Marker) -> (Block, usize) {
    let mut items = Vec::new();
    let mut tight = true;
    let mut m = first;
    loop {
        let mut item_lines = vec![lines[i].from(m.content_byte)];
        let mut j = i + 1;
        let mut prev_blank = m.empty;
        while j < lines.len() {
            let l = lines[j];
            if is_blank(l.text) {
                let mut k = j;
                while k < lines.len() && is_blank(lines[k].text) {
                    k += 1;
                }
                if k < lines.len() && leading_ws(lines[k].text).0 >= m.width && !(m.empty && item_lines.len() == 1) {
                    for blank in &lines[j..k] {
                        item_lines.push(Line { off: blank.off, text: "" });
                    }
                    tight = false;
                    prev_blank = true;
                    j = k;
                    continue;
                }
                break;
            }
            if leading_ws(l.text).0 >= m.width {
                item_lines.push(strip_cols(l, m.width));
                prev_blank = false;
                j += 1;
                continue;
            }
            // Less indented than the item content: only a lazy paragraph continuation stays.
            if prev_blank || list_marker(l.text).is_some() || interrupts_paragraph(l) {
                break;
            }
            item_lines.push(strip_leading(l));
            j += 1;
        }
        items.push(parse_blocks(&item_lines));

        let mut k = j;
        while k < lines.len() && is_blank(lines[k].text) {
            k += 1;
        }
        if k < lines.len() {
            if let Some(next) = list_marker(lines[k].text) {
                if same_list_type(&m, &next) && !is_thematic_break(lines[k].text) {
                    if k > j {
                        tight = false;
                    }
                    i = k;
                    m = next;
                    continue;
                }
            }
        }
        let block = Block::List { ordered: first.ordered, start: first.start, tight, items };
        return (block, j);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ast::Inline;

    #[test]
    fn heading_closing_sequence_is_stripped() {
        let d = parse_document("## Title ##\n#nottitle\n");
        assert_eq!(d.blocks[0], Block::Heading { level: 2, content: vec![Inline::Text("Title".into())] });
        assert!(matches!(d.blocks[1], Block::Paragraph(_)));
    }

    #[test]
    fn front_matter_is_skipped() {
        let d = parse_document("---\ntags: x\n---\n# H\n");
        assert_eq!(d.blocks.len(), 1);
    }

    #[test]
    fn unclosed_fence_runs_to_end() {
        let d = parse_document("```js\na\n\nb");
        assert_eq!(d.blocks, vec![Block::CodeBlock { lang: Some("js".into()), body: "a\n\nb\n".into() }]);
    }

    #[test]
    fn nested_and_loose_lists() {
        let d = parse_document("- a\n  - b\n- c\n\n1. x\n\n2. y\n");
        match &d.blocks[0] {
            Block::List { ordered: false, tight: true, items, .. } => {
                assert_eq!(items.len(), 2);
                assert!(matches!(items[0][1], Block::List { .. }));
            }
            other => panic!("{other:?}"),
        }
        assert!(matches!(&d.blocks[1], Block::List { ordered: true, tight: false, items, .. } if items.len() == 2));
    }
}
