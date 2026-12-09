#[path = "core/parse_core.rs"]
mod parse_core;

use std::io::{self, Read};

fn esc(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out
}

fn str_list(items: &[String]) -> String {
    let parts: Vec<String> = items.iter().map(|s| format!("\"{}\"", esc(s))).collect();
    format!("[{}]", parts.join(","))
}

fn main() {
    let mut src = String::new();
    if io::stdin().read_to_string(&mut src).is_err() {
        std::process::exit(1);
    }
    match parse_core::parse_justfile(&src) {
        Ok(jf) => {
            let recs: Vec<String> = jf
                .recipes
                .iter()
                .map(|r| {
                    format!(
                        "{{\"name\":\"{}\",\"deps\":{},\"commands\":{}}}",
                        esc(&r.name),
                        str_list(&r.deps),
                        str_list(&r.commands),
                    )
                })
                .collect();
            println!("[{}]", recs.join(","));
        }
        Err(e) => {
            eprintln!("{}", e);
            std::process::exit(2);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::parse_core::{expand_vars, is_valid_ident, parse_justfile};

    #[test]
    fn parses_vars_and_recipes_with_expansion() {
        assert!(is_valid_ident("build-v2"));
        assert!(!is_valid_ident("1bad"));
        let vars = vec![("ver".to_string(), "1.0".to_string())];
        assert_eq!(expand_vars("v={{ ver }}", &vars), Ok("v=1.0".to_string()));
        assert!(expand_vars("v={{missing}}", &vars).is_err());

        let jf = parse_justfile("ver := \"1.0\"\nlint:\n  echo lint\nbuild: lint\n  echo build-{{ver}}\n")
            .expect("valid justfile");
        assert_eq!(jf.recipes.len(), 2);
        assert_eq!(jf.recipes[1].commands, vec!["echo build-1.0".to_string()]);
    }

    #[test]
    fn rejects_invalid_justfiles() {
        assert!(parse_justfile("lint:\n  echo a\nlint:\n  echo b\n").is_err());
        assert!(parse_justfile("  echo orphan\n").is_err());
        assert!(parse_justfile("build:\n  echo {{missing}}\n").is_err());
    }
}
