def match_required_sections(sections):
    matched = {}
    errors = []
    for key, keywords, label in REQUIRED_SECTIONS:
        title = next((t for t in sections if any(k in t.lower() for k in keywords)), None)
        body = sections[title].strip() if title is not None else ""
        if not body:
            errors.append(f"結構圖.md / structure_map.md 缺少或空白段落：「## {label}」")
        else:
            matched[key] = body
    return {"matched": matched, "errors": errors}
