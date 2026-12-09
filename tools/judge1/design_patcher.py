import re

SECTION_RE = r"(?m)^###\s+([^\s#]+)\s*$"


def split_design_sections(design_text):
    text = design_text or ""
    matches = list(re.finditer(SECTION_RE, text))
    if not matches:
        return {"preamble": text.strip(), "order": [], "sections": {}}
    preamble = text[:matches[0].start()].strip()
    order = []
    sections = {}
    for i, m in enumerate(matches):
        name = m.group(1)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[m.start():end].strip()
        if name not in order:
            order.append(name)
    return {"preamble": preamble, "order": order, "sections": sections}


def merge_design_sections(base_text, patch_text, only_fns):
    base = split_design_sections(base_text)
    patch = split_design_sections(patch_text)
    targets = set(only_fns or [])
    blocks = [
        patch["sections"][name]
        if (name in targets and name in patch["sections"])
        else base["sections"][name]
        for name in base["order"]
    ]
    parts = ([base["preamble"]] if base["preamble"] else []) + blocks
    if not parts:
        return ""
    return "\n\n".join(parts) + "\n"


pass
