#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Recipe {
    pub name: String,
    pub deps: Vec<String>,
    pub commands: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Justfile {
    pub vars: Vec<(String, String)>,
    pub recipes: Vec<Recipe>,
}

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

pub fn parse_justfile(source: &str) -> Result<Justfile, String> {
    let err = || "invalid justfile".to_string();
    let (mut vars, mut recipes): (Vec<(String, String)>, Vec<Recipe>) = (Vec::new(), Vec::new());
    for raw in source.lines().filter(|l| !l.trim().is_empty() && !l.trim().starts_with('#')) {
        if raw.starts_with(' ') || raw.starts_with('\t') {
            recipes.last_mut().ok_or_else(err)?.commands.push(expand_vars(raw.trim(), &vars).map_err(|_| err())?);
        } else if let Some((k, v)) = raw.split_once(":=") {
            let (key, val) = (k.trim(), v.trim());
            let inner = val.strip_prefix('"').and_then(|s| s.strip_suffix('"'));
            let ok = [is_valid_ident(key), inner.is_some(), !vars.iter().any(|(x, _)| x == key)];
            if !ok.into_iter().all(|b| b) { return Err(err()); }
            vars.push((key.to_string(), inner.ok_or_else(err)?.to_string()));
        } else {
            let (n, ds) = raw.split_once(':').ok_or_else(err)?;
            let (name, deps): (&str, Vec<String>) = (n.trim(), ds.split_whitespace().map(str::to_string).collect());
            let ok = [is_valid_ident(name), !recipes.iter().any(|r| r.name == name), deps.iter().all(|d| is_valid_ident(d))];
            if !ok.into_iter().all(|b| b) { return Err(err()); }
            recipes.push(Recipe { name: name.to_string(), deps, commands: Vec::new() });
        }
    }
    Ok(Justfile { vars, recipes })
}
