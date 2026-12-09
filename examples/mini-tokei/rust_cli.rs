#[path = "core/count_core.rs"]
mod count_core;

use std::env;
use std::fs;
use std::path::Path;

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let mut items = Vec::new();
    for path_str in args {
        let p = Path::new(&path_str);
        let ext = p.extension().and_then(|s| s.to_str()).unwrap_or("");
        if let Some(syn) = count_core::detect_syntax(ext) {
            if let Ok(src) = fs::read_to_string(p) {
                let st = count_core::count_source(&src, &syn);
                items.push(format!(
                    "{{\"language\":\"{}\",\"blanks\":{},\"comments\":{},\"code\":{},\"lines\":{}}}",
                    syn.name, st.blanks, st.comments, st.code, st.lines
                ));
            }
        }
    }
    println!("[{}]", items.join(","));
}

#[cfg(test)]
mod tests {
    use super::count_core::{classify_line, count_source, detect_syntax, LineKind};

    #[test]
    fn handles_strings_with_slashes_and_nested_rust_comments() {
        let rs = detect_syntax(".RS").expect("rust syntax");
        let src = concat!(
            "let url = \"https://example.com /* not a comment */\"; // trailing\n",
            "/* outer /* nested */ still comment */\n",
            "/* multi\n",
            "   line */\n",
            "\n",
            "fn main() {}\n",
        );
        let st = count_source(src, &rs);
        assert_eq!(st.code, 2);
        assert_eq!(st.comments, 3);
        assert_eq!(st.blanks, 1);
        assert_eq!(st.lines, 6);
    }

    #[test]
    fn handles_hash_language_and_escaped_quotes() {
        let py = detect_syntax("py").expect("python syntax");
        let (k, d) = classify_line("s = \"a \\\" # not comment\"", &py, 0);
        assert_eq!((k, d), (LineKind::Code, 0));
        assert!(detect_syntax("unknown_ext").is_none());
    }
}
