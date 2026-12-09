"""Fixtures for local-vault, written only from prompt.md.
render  : CommonMark-subset documents; expected HTML from markdown-it-py ('commonmark' preset) = the CommonMark reference behaviour.
          Inputs use only the requested subset. Compared after normalisation (see check.py).
wikirender: text content of rendered HTML must show display text (alias or target) and never '[[' outside code.
extract : wiki-links and tags, hand-written; compared as sets (case-insensitive targets/tags).
rename  : hand-written; exact expected bodies.
vault   : graph / search / stats over small hand-designed vaults; expected values computed by the reference below.
Cases that depend on choices the prompt leaves open are marked policy."""
import json, random, re, os
from markdown_it import MarkdownIt
MD = MarkdownIt("commonmark", {"html": False})  # v2: the prompt requires escaping user-typed &, <, > (no raw HTML pass-through)
OUT = {}

# ---------------- render ----------------
R = []
def r(name, src, policy=False): R.append({"name": name, "markdown": src, "html": MD.render(src), "policy": policy})
r("headings 1-6", "# One\n\n## Two\n\n### Three\n\n#### Four\n\n##### Five\n\n###### Six\n")
r("paragraph soft break", "line one\nline two\n\nnext para\n")
r("bullet dash", "- a\n- b\n- c\n")
r("bullet star", "* a\n* b\n")
r("ordered", "1. first\n2. second\n3. third\n")
r("fence with lang", "```rust\nfn main() { let a = 1 < 2 && b > c; }\n```\n")
r("fence without lang", "```\n<div>raw</div> & stuff\n```\n")
r("inline code escaping", "use `a < b && c > d` here\n")
r("bold italic", "some **bold** and *italic* text\n")
r("link", "see [the docs](https://example.com/a?b=1) now\n")
r("escaping in text", "a & b < c > d\n")
r("html-like text is escaped", "<script>alert(1)</script>\n")
r("mixed inline", "**bold** then `code` then *it* then [l](u)\n")
r("heading with inline", "## Title with `code` and **bold**\n")
r("list with inline", "- **a** item\n- item with `x<y`\n- [link](http://x)\n")
r("blocks together", "# H\n\npara\n\n- x\n- y\n\n```py\nprint(1 < 2)\n```\n\nend\n")
r("hash not heading without space", "#notheading here\n")
r("seven hashes is paragraph", "####### seven\n")
r("star inside word stays", "a*b*c and 2 * 3 * 4\n", policy=True)
r("ordered list start 3", "3. a\n4. b\n", policy=True)
rnd = random.Random(42)
words = ["alpha", "beta", "gamma", "a&b", "x<y", "p>q", "note", "value", "plain"]
def inline():
    parts = []
    for _ in range(rnd.randint(2, 6)):
        k = rnd.random()
        w = rnd.choice(words)
        if k < 0.15: parts.append(f"**{w}**")
        elif k < 0.3: parts.append(f"*{w}*")
        elif k < 0.42: parts.append(f"`{w} < {rnd.choice(words)}`")
        elif k < 0.52: parts.append(f"[{w}](https://ex.com/{rnd.randint(1,99)})")
        else: parts.append(w)
    return " ".join(parts)
for i in range(60):
    blocks = []
    for _ in range(rnd.randint(1, 5)):
        k = rnd.random()
        if k < 0.2: blocks.append("#" * rnd.randint(1, 6) + " " + inline())
        elif k < 0.45: blocks.append(inline() + ("\n" + inline() if rnd.random() < 0.3 else ""))
        elif k < 0.6: blocks.append("\n".join(rnd.choice(["- ", "* "]) [:1] + " " + inline() for _ in range(rnd.randint(1, 4))) if False else "\n".join(("- " if rnd.random()<2 else "") + inline() for _ in range(rnd.randint(1, 4))))
        elif k < 0.72: blocks.append("\n".join(f"{n}. " + inline() for n in range(1, rnd.randint(2, 5))))
        else:
            lang = rnd.choice(["", "rust", "ts", "python"])
            body = "\n".join(rnd.choice(["let x = 1 < 2;", "a && b > c", "<b>not html</b>", "# not a heading", "- not a list", "[[NotALink]] #nottag"]) for _ in range(rnd.randint(1, 3)))
            blocks.append(f"```{lang}\n{body}\n```")
    # v2: never put two lists of the same kind next to each other (CommonMark would merge them into one loose list,
    # which is outside the requested subset); separate them with a paragraph.
    fixed = []
    for blk in blocks:
        kind = "ul" if blk.startswith("- ") else ("ol" if blk[:3] == "1. " else None)
        prev = ("ul" if fixed and fixed[-1].startswith("- ") else ("ol" if fixed and fixed[-1][:3] == "1. " else None))
        if kind and kind == prev: fixed.append("between " + inline())
        fixed.append(blk)
    r(f"random-{i:02d}", "\n\n".join(fixed) + "\n")
OUT["render"] = R

# ---------------- wiki-link rendering (text content) ----------------
W = []
def w(name, src, text, policy=False): W.append({"name": name, "markdown": src, "text": text, "policy": policy})
w("plain wikilink shows target", "See [[Project Plan]] today\n", "See Project Plan today")
w("aliased wikilink shows display", "See [[Project Plan|the plan]] today\n", "See the plan today")
w("wikilink in inline code stays literal", "Code `[[Keep]]` here\n", "Code [[Keep]] here")
w("wikilink in fence stays literal", "```\n[[Keep]]\n```\n", "[[Keep]]")
w("two wikilinks", "[[A]] and [[B|bee]]\n", "A and bee")
OUT["wikirender"] = W

# ---------------- extract ----------------
X = []
def x(name, src, links, tags, policy=False): X.append({"name": name, "markdown": src, "links": links, "tags": tags, "policy": policy})
x("simple link", "Go to [[Alpha]].\n", [["Alpha", "Alpha"]], [])
x("aliased link", "Go to [[Alpha|first]].\n", [["Alpha", "first"]], [])
x("several links", "[[A]] then [[B|bee]] and [[C]]\n", [["A", "A"], ["B", "bee"], ["C", "C"]], [])
x("links in list and heading", "# About [[Topic]]\n\n- see [[Other]]\n", [["Topic", "Topic"], ["Other", "Other"]], [])
x("ignore link in fence", "```\n[[Hidden]]\n```\n\n[[Shown]]\n", [["Shown", "Shown"]], [])
x("ignore link in inline code", "Use `[[Hidden]]` but [[Shown]]\n", [["Shown", "Shown"]], [])
x("simple tags", "Tagged #work and #home today\n", [], ["work", "home"])
x("tag with trailing punctuation", "Done #todo.\n", [], ["todo"])
x("heading hash is not a tag", "# Heading\n\ntext #real\n", [], ["real"])
x("tag at line start", "#first word\n", [], ["first"])
x("ignore tag in fence", "```\n#hidden\n```\n#shown\n", [], ["shown"])
x("ignore tag in inline code", "`#hidden` and #shown\n", [], ["shown"])
x("tags with dash and underscore", "#my-tag and #my_tag\n", [], ["my-tag", "my_tag"])
x("link and tag together", "[[Note]] #idea\n", [["Note", "Note"]], ["idea"])
x("fence with lang hides both", "```md\n[[X]] #y\n```\n", [], [])
x("policy: hash inside word is not a tag", "a#b c#d\n", [], [], policy=True)
x("policy: numeric-only tag ignored", "#123 #2026\n", [], [], policy=True)
x("policy: nested tag kept whole", "#area/sub\n", [], ["area/sub"], policy=True)
OUT["extract"] = X

# ---------------- rename ----------------
N = []
def n(name, notes, old, new, expect, policy=False): N.append({"name": name, "notes": notes, "old": old, "new": new, "expect": expect, "policy": policy})
n("plain and alias", {"Hub": "See [[Old Note]] and [[Old Note|that one]].\n"}, "Old Note", "New Note",
  {"Hub": "See [[New Note]] and [[New Note|that one]].\n"})
n("case-insensitive match", {"Hub": "[[old note]] / [[OLD NOTE|x]]\n"}, "Old Note", "New Note", {"Hub": "[[New Note]] / [[New Note|x]]\n"})
n("other links untouched", {"Hub": "[[Old Note 2]] [[Older Note]] [[Old Note]]\n"}, "Old Note", "New Note",
  {"Hub": "[[Old Note 2]] [[Older Note]] [[New Note]]\n"})
n("plain text untouched", {"Hub": "Old Note is mentioned but [[Old Note]] links\n"}, "Old Note", "New Note",
  {"Hub": "Old Note is mentioned but [[New Note]] links\n"})
n("code fence untouched", {"Hub": "```\n[[Old Note]]\n```\n[[Old Note]]\n"}, "Old Note", "New Note",
  {"Hub": "```\n[[Old Note]]\n```\n[[New Note]]\n"})
n("inline code untouched", {"Hub": "`[[Old Note]]` vs [[Old Note]]\n"}, "Old Note", "New Note", {"Hub": "`[[Old Note]]` vs [[New Note]]\n"})
n("across several notes", {"A": "[[Old Note]]\n", "B": "nothing\n", "C": "x [[Old Note|y]] z\n"}, "Old Note", "New Note",
  {"A": "[[New Note]]\n", "B": "nothing\n", "C": "x [[New Note|y]] z\n"})
OUT["rename"] = N

# ---------------- vault (graph, search, stats) ----------------
def ref_parse(body):
    lines = body.split("\n"); out_links, out_tags, infence = [], [], False
    for line in lines:
        if line.startswith("```"): infence = not infence; continue
        if infence: continue
        line = re.sub(r"`[^`]*`", "", line)
        for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", line): out_links.append(m.group(1).strip())
        if not re.match(r"#{1,6} ", line) or True:
            text = re.sub(r"^#{1,6} ", "", line)
            for m in re.finditer(r"(?:(?<=\s)|^)#([A-Za-z0-9_\-/]*[A-Za-z_\-/][A-Za-z0-9_\-/]*)", text): out_tags.append(m.group(1).lower())
    return out_links, out_tags
def ref_vault(notes):
    canon = {t.lower(): t for t in notes}
    out, back, broken, tags = {t: set() for t in notes}, {t: set() for t in notes}, set(), {}
    for t, body in notes.items():
        links, tg = ref_parse(body)
        for l in links:
            if l.lower() in canon:
                out[t].add(canon[l.lower()]); back[canon[l.lower()]].add(t)
            else: broken.add((t, l.lower()))
        for g in set(tg): tags[g] = tags.get(g, 0) + 1
    orphans = sorted(t for t in notes if not out[t] and not back[t])
    return {"outgoing": {t: sorted(v) for t, v in out.items()}, "backlinks": {t: sorted(v) for t, v in back.items()},
            "orphans": orphans, "broken": sorted([list(b) for b in broken]), "note_count": len(notes), "tags": tags}
def ref_search(notes, q):
    q = q.lower(); title = sorted(t for t in notes if q in t.lower()); body = sorted(t for t in notes if t not in title and q in notes[t].lower())
    return title, body
VAULTS = {
 "small": {
   "Home": "Welcome. See [[Projects]] and [[Reading List|books]].\n#index\n",
   "Projects": "Active: [[Garden]], [[Home]].\nAlso [[Missing Page]].\n#work\n",
   "Garden": "Plant tomatoes. Back to [[projects]].\n#home #outdoor\n",
   "Reading List": "Books about gardens and design.\n#reading\n",
   "Lonely": "Nobody links here and I link nowhere.\n#misc\n",
   "Code Notes": "```\n[[Garden]] #ignored\n```\nInline `[[Home]]` too. Real link to [[Garden]].\n#dev\n",
 },
 "search": {
   "Gardening Basics": "Soil, water, light.\n",
   "Tools": "A good gardening fork helps.\n",
   "Recipes": "Tomato soup from the garden.\n",
   "Travel": "Paris in spring.\n",
   "Garden Log": "Planted beans.\n",
 },
}
V = []
for vname, notes in VAULTS.items():
    exp = ref_vault(notes)
    V.append({"name": vname, "notes": notes, "expect": exp,
              "search": [{"query": q, "title": ref_search(notes, q)[0], "body": ref_search(notes, q)[1], "policy": q == "home"}
                         for q in (["garden", "GARDEN", "soup", "zzz"] if vname == "search" else ["home", "books", "nobody"])],
              "tagfilter": [{"tag": t, "notes": sorted(k for k, b in notes.items() if t in ref_parse(b)[1])} for t in sorted(exp["tags"])]})
OUT["vault"] = V
json.dump(OUT, open(os.path.join(os.path.dirname(__file__), "..", "fixtures.json"), "w"), indent=1, ensure_ascii=False)
print({k: len(v) for k, v in OUT.items()})
print(json.dumps(V[0]["expect"], indent=1)[:1500])
