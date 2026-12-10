def split_h2_sections(text):
    sections = {}
    chunks = re.split(r"(?m)^## ", text)
    for chunk in chunks[1:]:
        title, _, body = chunk.partition("\n")
        sections[title.strip()] = body.strip()
    return sections


def unread_errors(matched):
    return [
        f"結構圖.md「{key}」段落仍含「沒讀」，必須實際讀過才能開工"
        for key in UNREAD_CHECK_KEYS
        if key in matched and any(m in matched[key] for m in UNREAD_MARKERS)
    ]
