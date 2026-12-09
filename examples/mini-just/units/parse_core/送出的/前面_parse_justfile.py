pub fn is_valid_ident(name: &str) -> bool {
    let mut chars = name.chars();
    match chars.next() {
        Some(c) if c.is_ascii_alphabetic() || c == '_' => {
            chars.all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-')
        }
        _ => false,
    }
}


pub fn expand_vars(template: &str, vars: &[(String, String)]) -> Result<String, String> {
    let mut result = String::new();
    let mut rest = template;
    while let Some(start) = rest.find("{{") {
        result.push_str(&rest[..start]);
        let after = &rest[start + 2..];
        match after.find("}}") {
            Some(end) => {
                let key = after[..end].trim();
                if key.is_empty() {
                    return Err("invalid template".to_string());
                }
                match vars.iter().find(|(k, _)| k == key) {
                    Some((_, v)) => result.push_str(v),
                    None => return Err("invalid template".to_string()),
                }
                rest = &after[end + 2..];
            }
            None => return Err("invalid template".to_string()),
        }
    }
    result.push_str(rest);
    Ok(result)
}
