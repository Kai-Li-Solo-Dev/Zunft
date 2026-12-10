def find_placeholder_marker(text):
    for marker in PLACEHOLDER_SMAP_MARKERS:
        if marker in text:
            return marker
    return None


def split_h2_sections(text):
    sections = {}
    chunks = re.split(r"(?m)^## ", text)
    for chunk in chunks[1:]:
        title, _, body = chunk.partition("\n")
        sections[title.strip()] = body.strip()
    return sections


def match_required_sections(sections):
    matched = {}
    errors = []
    for key, keywords, label in REQUIRED_SECTIONS:
        pat = "|".join(re.escape(k) for k in keywords)
        title = next((t for t in sections if re.search(pat, t.lower())), None)
        body = sections.get(title, "").strip()
        if not body:
            errors.append(f"結構圖.md / structure_map.md 缺少或空白段落：「## {label}」")
        else:
            matched[key] = body
    return {"matched": matched, "errors": errors}


def unread_errors(matched):
    return [
        f"結構圖.md「{key}」段落仍含「沒讀」，必須實際讀過才能開工"
        for key in UNREAD_CHECK_KEYS
        if key in matched and any(m in matched[key] for m in UNREAD_MARKERS)
    ]


def placeholder_errors(text):
    marker = find_placeholder_marker(text)
    if marker is None:
        return []
    return [f"structure_map.md still contains unedited placeholder ({marker!r}); follow skills/structure-map/SKILL.md"]


def parse_meta_deps(meta):
    deps = []
    for seg in re.split(r"[｜|；;]", meta):
        if not DEP_KEY_RE.search(seg):
            continue
        rhs = "".join(re.split(r"[:：]", seg, maxsplit=1)[1:])
        deps += [name for name in (tok.strip("` ") for tok in re.split(r"[、,，\s]+", rhs)) if name.lower() not in DEP_SKIP_TOKENS]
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


def parse_units_section(body):
    return [unit for line in body.split("\n") if line.strip() if (unit := parse_unit_line(line)) is not None]


def duplicate_name_errors(units):
    names = [u["name"] for u in units]
    return [f"結構圖.md 單元名稱重複：「{name}」" for name in dict.fromkeys(names) if names.count(name) > 1]


def unknown_dep_errors(units):
    declared = {u["name"] for u in units}
    return [f"結構圖.md 單元「{u['name']}」依賴未知的單元「{d}」" for u in units for d in u["deps"] if d not in declared]


def cycle_errors(units):
    declared = {u["name"] for u in units}
    graph = {u["name"]: [d for d in u["deps"] if d in declared] for u in units}
    try:
        graphlib.TopologicalSorter(graph).prepare()
    except graphlib.CycleError as exc:
        return [f"結構圖.md 單元依賴出現循環（涉及「{exc.args[1][0]}」）"]
    return []


def validate_unit_deps(units):
    return duplicate_name_errors(units) + unknown_dep_errors(units) + cycle_errors(units)
