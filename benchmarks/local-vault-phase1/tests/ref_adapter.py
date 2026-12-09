"""Reference adapter used only to validate fixtures: markdown-it-py for HTML, regexes for links/tags/rename, the generator's vault reference."""
import json, re, sys, importlib.util, os
from markdown_it import MarkdownIt
spec = importlib.util.spec_from_file_location("g", os.path.join(os.path.dirname(__file__), "gen", "make_fixtures.py"))
src = open(spec.origin).read(); ns = {}
exec(src.split("VAULTS = {")[0].split("# ---------------- render")[0] + src[src.index("def ref_parse"):src.index("VAULTS = {")], ns)
MD = MarkdownIt("commonmark", {"html": False}); suite = sys.argv[1]; cases = json.load(sys.stdin); out = []
def outside_code(body, fn):
    res, infence = [], False
    for line in body.split("\n"):
        if line.startswith("```"): infence = not infence; res.append(line); continue
        if infence: res.append(line); continue
        parts = re.split(r"(`[^`]*`)", line)
        res.append("".join(p if p.startswith("`") else fn(p) for p in parts))
    return "\n".join(res)
for c in cases:
    if suite == "render":
        md = outside_code(c["markdown"], lambda s: re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m.group(2) or m.group(1), s))
        out.append({"html": MD.render(md)})
    elif suite == "extract":
        links = []
        def grab(s):
            for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", s): links.append([m.group(1), m.group(2) or m.group(1)])
            return s
        outside_code(c["markdown"], grab)
        out.append({"links": links, "tags": ns["ref_parse"](c["markdown"])[1]})
    elif suite == "rename":
        old = c["old"].lower()
        def rw(s): return re.sub(r"\[\[([^\]|]+)(\|[^\]]+)?\]\]", lambda m: f"[[{c['new']}{m.group(2) or ''}]]" if m.group(1).strip().lower() == old else m.group(0), s)
        out.append({"notes": {t: outside_code(b, rw) for t, b in c["notes"].items()}})
    else:
        v = ns["ref_vault"](c["notes"]); res = dict(v)
        res["search"] = {q: sum(ns["ref_search"](c["notes"], q), []) for q in c["queries"]}
        res["tagfilter"] = {t: sorted(k for k, b in c["notes"].items() if t in ns["ref_parse"](b)[1]) for t in c["tags"]}
        out.append(res)
print(json.dumps(out))
