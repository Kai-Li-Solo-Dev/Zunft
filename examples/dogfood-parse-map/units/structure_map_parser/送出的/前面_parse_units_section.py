def parse_meta_deps(meta):
    deps = []
    for seg in re.split(r"[｜|；;]", meta):
        if not (("依賴" in seg or "dep" in seg.lower()) and (":" in seg or "：" in seg)):
            continue
        rhs = re.split(r"[:：]", seg, maxsplit=1)[1]
        for tok in re.split(r"[、,，\s]+", rhs):
            name = tok.strip("` ")
            if name and name.lower() not in NONE_DEP_TOKENS:
                deps.append(name)
    return deps


def parse_unit_line(line):
    m = UNIT_ROW_RE.match(line.strip())
    if m is None:
        return None
    meta = m.group(2).strip()
    desc = m.group(3).strip()
    if not desc:
        return None
    deps = parse_meta_deps(meta)
    return {"name": m.group(1), "meta": meta, "deps": deps, "desc": desc}
