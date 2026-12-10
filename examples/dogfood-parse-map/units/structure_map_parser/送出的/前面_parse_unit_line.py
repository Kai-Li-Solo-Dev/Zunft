def parse_meta_deps(meta):
    deps = []
    for seg in re.split(r"[｜|；;]", meta):
        if not DEP_KEY_RE.search(seg):
            continue
        rhs = "".join(re.split(r"[:：]", seg, maxsplit=1)[1:])
        deps += [name for name in (tok.strip("` ") for tok in re.split(r"[、,，\s]+", rhs)) if name.lower() not in DEP_SKIP_TOKENS]
    return deps
