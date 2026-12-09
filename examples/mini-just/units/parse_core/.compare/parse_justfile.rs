pub fn parse_justfile(source: &str) -> Result<Justfile, String> {
    let err = || "invalid justfile".to_string();
    let (mut vars, mut recipes): (Vec<(String, String)>, Vec<Recipe>) = (Vec::new(), Vec::new());
    for raw in source.lines().filter(|l| !l.trim().is_empty() && !l.trim().starts_with('#')) {
        if raw.starts_with([' ', '\t']) {
            recipes.last_mut().ok_or_else(err)?.commands.push(expand_vars(raw.trim(), &vars).map_err(|_| err())?);
        } else if let Some((k, v)) = raw.split_once(":=") {
            let (key, val) = (k.trim(), v.trim());
            let ok = [is_valid_ident(key), val.len() >= 2, val.starts_with('"'), val.ends_with('"'), !vars.iter().any(|(x, _)| x == key)];
            if !ok.into_iter().all(|b| b) { return Err(err()); }
            vars.push((key.to_string(), val[1..val.len() - 1].to_string()));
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
