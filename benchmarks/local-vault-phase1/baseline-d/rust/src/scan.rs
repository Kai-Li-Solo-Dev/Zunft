//! Shared lexical helpers: fenced-code detection, inline code spans and code
//! masking. The block renderer and the link extractor both use these, so the
//! question "is this inside code?" has one answer.
//!
//! Decision: inline code spans are confined to a single line.

use std::ops::Range;

/// If `line` opens a backtick fence (3+ backticks, optional info string),
/// returns the fence length and the trimmed info string.
pub fn fence_open(line: &str) -> Option<(usize, &str)> {
    let t = line.trim_start();
    let n = t.bytes().take_while(|&b| b == b'`').count();
    if n < 3 {
        return None;
    }
    let info = t[n..].trim();
    if info.contains('`') {
        return None;
    }
    Some((n, info))
}

/// True if `line` closes a fence that was opened with `open_len` backticks.
pub fn fence_close(line: &str, open_len: usize) -> bool {
    let t = line.trim();
    t.len() >= open_len && t.bytes().all(|b| b == b'`')
}

/// Byte ranges (delimiters included) of inline code spans within one line.
/// A run of N backticks opens a span that closes at the next run of exactly N.
/// A run with no closing partner is literal text.
pub fn code_span_ranges(line: &str) -> Vec<Range<usize>> {
    let b = line.as_bytes();
    let mut out = Vec::new();
    let mut i = 0;
    while i < b.len() {
        if b[i] != b'`' {
            i += 1;
            continue;
        }
        let start = i;
        while i < b.len() && b[i] == b'`' {
            i += 1;
        }
        let n = i - start;
        let mut j = i;
        let mut close_end = None;
        while j < b.len() {
            if b[j] == b'`' {
                let run_start = j;
                while j < b.len() && b[j] == b'`' {
                    j += 1;
                }
                if j - run_start == n {
                    close_end = Some(j);
                    break;
                }
            } else {
                j += 1;
            }
        }
        if let Some(end) = close_end {
            out.push(start..end);
            i = end;
        }
    }
    out
}

/// Returns `src` with every byte of fenced code blocks (fence lines included)
/// and of inline code spans replaced by an ASCII space. Newlines are kept, so
/// byte offsets and line numbers of the result match the input exactly.
pub fn mask_code(src: &str) -> String {
    let mut out = String::with_capacity(src.len());
    let mut fence: Option<usize> = None;
    for raw in src.split_inclusive('\n') {
        let line = raw.strip_suffix('\n').unwrap_or(raw);
        let newline = &raw[line.len()..];
        if let Some(n) = fence {
            if fence_close(line, n) {
                fence = None;
            }
            push_spaces(&mut out, line.len());
        } else if let Some((n, _)) = fence_open(line) {
            fence = Some(n);
            push_spaces(&mut out, line.len());
        } else {
            let mut prev = 0;
            for r in code_span_ranges(line) {
                out.push_str(&line[prev..r.start]);
                push_spaces(&mut out, r.len());
                prev = r.end;
            }
            out.push_str(&line[prev..]);
        }
        out.push_str(newline);
    }
    out
}

fn push_spaces(out: &mut String, n: usize) {
    for _ in 0..n {
        out.push(' ');
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fence_detection() {
        assert_eq!(fence_open("```rust"), Some((3, "rust")));
        assert_eq!(fence_open("   ````"), Some((4, "")));
        assert_eq!(fence_open("``not"), None);
        assert!(fence_close("```", 3));
        assert!(!fence_close("``", 3));
        assert!(!fence_close("```js", 3));
    }

    #[test]
    fn code_spans_match_equal_runs() {
        assert_eq!(code_span_ranges("a `b` c"), vec![2..5]);
        assert_eq!(code_span_ranges("``a ` b``"), vec![0..9]);
        assert!(code_span_ranges("unclosed `x").is_empty());
    }

    #[test]
    fn mask_keeps_offsets_and_newlines() {
        let src = "see `[[x]]`\n```\n[[y]]\n```\n[[z]]\n";
        let m = mask_code(src);
        assert_eq!(m.len(), src.len());
        assert!(!m.contains("[[x]]"));
        assert!(!m.contains("[[y]]"));
        assert!(m.contains("[[z]]"));
        assert_eq!(m.matches('\n').count(), src.matches('\n').count());
    }
}
