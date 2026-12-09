"""Score one group's adapter against fixtures.json.
Usage: python3 check.py <adapter command...>     (the adapter is run as `<cmd> <suite>`, JSON list on stdin, JSON list on stdout)
  render     : {markdown}                 -> {html}
  extract    : {markdown}                 -> {links: [[target, display], ...], tags: [...]}
  rename     : {notes:{title:body}, old, new} -> {notes:{title:body}}
  vault      : {notes:{title:body}, queries:[...], tags:[...]} ->
               {outgoing:{t:[..]}, backlinks:{t:[..]}, orphans:[..], broken:[[src,target],..], note_count, tags:{tag:n},
                search:{query:[titles in rank order]}, tagfilter:{tag:[titles]}}
An answer may be {"error": "..."}.
HTML is compared after normalisation: &quot; -> ", whitespace between tags removed, whitespace runs collapsed,
class attributes on <code> removed (the language class is checked separately as a policy item)."""
import json, os, re, subprocess, sys, html as H
HERE = os.path.dirname(os.path.abspath(__file__)); F = json.load(open(os.path.join(HERE, "fixtures.json")))
cmd = sys.argv[1:]; ROWS = []

def run(suite, cases):
    p = subprocess.run(cmd + [suite], input=json.dumps(cases), capture_output=True, text=True, timeout=600)
    if p.returncode: print(f"[{suite}] adapter failed: {p.stderr[-800:]}"); return [{"error": "adapter failed"}] * len(cases)
    return json.loads(p.stdout)
def row(suite, name, policy, ok, why=""): ROWS.append((suite, name, policy, ok, why))
def norm(h):
    h = h.replace("&quot;", '"').replace("&#39;", "'")
    h = re.sub(r'(<code)\s+class="[^"]*"', r"\1", h)
    h = re.sub(r">\s+<", "><", h); h = re.sub(r"\s+", " ", h).strip()
    return h
def text(h):
    h = re.sub(r"<[^>]+>", "", h); return re.sub(r"\s+", " ", H.unescape(h)).strip()

# render
cs = F["render"]; ans = run("render", [{"markdown": c["markdown"]} for c in cs])
for c, a in zip(cs, ans):
    got = a.get("html", "")
    row("render", c["name"], c["policy"], "error" not in a and norm(got) == norm(c["html"]), f"want {norm(c['html'])[:160]!r} got {norm(got)[:160]!r}")
    m = re.search(r'class="language-(\w+)"', c["html"])
    if m and not c["policy"]:
        row("render", c["name"] + " :: language class", True, f'language-{m.group(1)}' in got, "no language-<lang> class")
cs = F["wikirender"]; ans = run("render", [{"markdown": c["markdown"]} for c in cs])
for c, a in zip(cs, ans):
    row("wikirender", c["name"], c["policy"], "error" not in a and text(a.get("html", "")) == c["text"], f"want {c['text']!r} got {text(a.get('html',''))!r}")

# extract
cs = F["extract"]; ans = run("extract", [{"markdown": c["markdown"]} for c in cs])
for c, a in zip(cs, ans):
    if "error" in a: row("extract", c["name"], c["policy"], False, a["error"]); continue
    gl = {(str(t).strip().lower(), str(d)) for t, d in a.get("links", [])}; wl = {(t.lower(), d) for t, d in c["links"]}
    gt = {str(t).lstrip("#").lower() for t in a.get("tags", [])}; wt = {t.lower() for t in c["tags"]}
    row("extract", c["name"], c["policy"], gl == wl and gt == wt, f"links want {sorted(wl)} got {sorted(gl)}; tags want {sorted(wt)} got {sorted(gt)}")

# rename
cs = F["rename"]; ans = run("rename", [{"notes": c["notes"], "old": c["old"], "new": c["new"]} for c in cs])
for c, a in zip(cs, ans):
    got = a.get("notes", {}) if "error" not in a else {}
    ok = all(got.get(t) == body for t, body in c["expect"].items())
    row("rename", c["name"], c["policy"], ok, f"want {c['expect']} got {got}")

# vault
cs = F["vault"]
ans = run("vault", [{"notes": c["notes"], "queries": [s["query"] for s in c["search"]], "tags": [t["tag"] for t in c["tagfilter"]]} for c in cs])
for c, a in zip(cs, ans):
    n = c["name"]; e = c["expect"]
    if "error" in a:
        row("vault", n, False, False, a["error"]); continue
    L = lambda xs: sorted(str(x).lower() for x in xs)
    for t in c["notes"]:
        row("vault", f"{n} :: outgoing {t}", False, L(a.get("outgoing", {}).get(t, [])) == L(e["outgoing"][t]), f"want {e['outgoing'][t]} got {a.get('outgoing',{}).get(t)}")
        bl = a.get("backlinks", {}).get(t, [])
        row("vault", f"{n} :: backlinks {t}", False, L(bl) == L(e["backlinks"][t]), f"want {e['backlinks'][t]} got {bl}")
        row("vault", f"{n} :: backlinks {t} sorted", True, [str(x).lower() for x in bl] == L(bl), f"got {bl}")
    row("vault", f"{n} :: orphans", False, L(a.get("orphans", [])) == L(e["orphans"]), f"want {e['orphans']} got {a.get('orphans')}")
    gb = sorted((str(s).lower(), str(t).strip().lower()) for s, t in a.get("broken", []))
    row("vault", f"{n} :: broken links", False, gb == sorted((s.lower(), t) for s, t in e["broken"]), f"want {e['broken']} got {a.get('broken')}")
    row("vault", f"{n} :: note count", False, a.get("note_count") == e["note_count"], f"got {a.get('note_count')}")
    gtags = {str(k).lstrip("#").lower(): v for k, v in a.get("tags", {}).items()}
    row("vault", f"{n} :: tag counts", False, gtags == e["tags"], f"want {e['tags']} got {gtags}")
    for s in c["search"]:
        got = [str(x) for x in a.get("search", {}).get(s["query"], [])]
        want_set = set(s["title"]) | set(s["body"])
        row("vault", f"{n} :: search {s['query']!r} results", s["policy"], set(got) == want_set, f"want {sorted(want_set)} got {got}")
        ranked = set(got) == want_set and all(got.index(t) < got.index(b) for t in s["title"] for b in s["body"])
        row("vault", f"{n} :: search {s['query']!r} title before body", s["policy"], ranked, f"title {s['title']} body {s['body']} got {got}")
    for tf in c["tagfilter"]:
        got = a.get("tagfilter", {}).get(tf["tag"], [])
        row("vault", f"{n} :: tag filter #{tf['tag']}", False, L(got) == L(tf["notes"]), f"want {tf['notes']} got {got}")

for suite in ["render", "wikirender", "extract", "rename", "vault"]:
    rs = [r for r in ROWS if r[0] == suite]
    for s, name, pol, ok, why in rs:
        if not ok: print(f"FAILED{' (policy)' if pol else ''} [{s}] {name}: {why}")
    h = [r for r in rs if not r[2]]; p = [r for r in rs if r[2]]
    print(f"[{suite}] hard: {sum(r[3] for r in h)}/{len(h)} passed; policy: {sum(r[3] for r in p)}/{len(p)} passed")
