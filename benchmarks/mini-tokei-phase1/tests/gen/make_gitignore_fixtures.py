"""Generate .gitignore fixtures using real git as the oracle.
A file is ignored iff it, or any ancestor directory, is reported as ignored by
`git status --porcelain=v1 --ignored=matching --untracked-files=all`.
Only features named in the request are used: comments, blank lines, '*', trailing '/', leading/middle '/', '!' negation.
"""
import json, os, random, subprocess, tempfile, pathlib

def oracle(gitignore, files):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["git", "init", "-q", d], check=True)
        for f in files:
            p = pathlib.Path(d, f); p.parent.mkdir(parents=True, exist_ok=True); p.write_text("x\n")
        pathlib.Path(d, ".gitignore").write_text(gitignore)
        out = subprocess.run(["git", "-C", d, "status", "--porcelain=v1", "--ignored=matching", "--untracked-files=all"],
                             capture_output=True, text=True, check=True).stdout
        ign = {l[3:].rstrip("/") for l in out.splitlines() if l.startswith("!! ")}
        def is_ign(f):
            parts = f.split("/")
            return any("/".join(parts[:i]) in ign for i in range(1, len(parts) + 1))
        return sorted(f for f in files if is_ign(f))

HAND = [
    ("comments and blanks", "# comment\n\n*.log\n   \n# !keep.log\n", ["a.log", "b.txt", "src/c.log", "# comment"]),
    ("wildcard any depth", "*.o\n", ["a.o", "x/b.o", "x/y/c.o", "a.oo", "o"]),
    ("star in middle", "foo*bar\n", ["foobar", "fooXbar", "foo/bar", "dir/fooZZbar", "foobarx"]),
    ("dir-only trailing slash", "logs/\n", ["logs/a.txt", "x/logs/b.txt", "logsfile", "dir/logs"]),
    ("leading slash anchors to root", "/build\n", ["build/a.o", "src/build/b.o", "build.txt"]),
    ("middle slash anchors", "docs/*.md\n", ["docs/a.md", "docs/sub/b.md", "x/docs/c.md", "docs/a.txt"]),
    ("negation last match wins", "*.log\n!keep.log\n", ["a.log", "keep.log", "sub/keep.log", "sub/b.log"]),
    ("re-ignore after negation", "*.log\n!keep.log\nkeep.log\n", ["a.log", "keep.log"]),
    ("cannot un-ignore inside ignored dir", "build/\n!build/keep.txt\n", ["build/keep.txt", "build/a.o", "keep.txt"]),
    ("un-ignore works via dir/* pattern", "build/*\n!build/keep.txt\n", ["build/keep.txt", "build/a.o", "build/sub/c.o"]),
    ("negated dir-only does not rescue file", "*.txt\n!notes/\n", ["notes/a.txt", "a.txt"]),
    ("anchored negation", "*.cfg\n!/root.cfg\n", ["root.cfg", "sub/root.cfg", "x.cfg"]),
    ("deep anchored path", "/src/gen/\n", ["src/gen/a.rs", "src/gen/sub/b.rs", "x/src/gen/c.rs", "src/general.rs"]),
    ("star does not cross slash", "a*/x\n", ["ab/x", "a/b/x", "abc/x/y"]),
    ("empty gitignore", "", ["a.log", "b/c.o"]),
]

def rand_pattern(r):
    seg = lambda: r.choice(["a", "b", "build", "src", "*.log", "*.o", "x*", "*", "keep.log", "c.md", "*.md"])
    p = seg() if r.random() < 0.6 else seg().replace("*.", "") + "/" + seg()
    if r.random() < 0.25: p = "/" + p
    if r.random() < 0.2: p = p + "/"
    if r.random() < 0.3: p = "!" + p
    return p

def rand_tree(r):
    dirs, files = ["a", "b", "build", "src", "x1", "docs"], ["keep.log", "e.log", "m.o", "c.md", "r.txt", "a.log"]
    out = set()
    for _ in range(r.randint(3, 9)):
        depth = r.randint(0, 2)
        out.add("/".join([r.choice(dirs) for _ in range(depth)] + [r.choice(files)]))
    return sorted(out)

def main():
    cases = [{"name": n, "gitignore": g, "files": sorted(f), "ignored": oracle(g, f)} for n, g, f in HAND]
    r = random.Random(20261210)
    for i in range(200):
        lines = [rand_pattern(r) for _ in range(r.randint(1, 5))]
        if r.random() < 0.2: lines.insert(r.randint(0, len(lines)), "# note")
        g = "\n".join(lines) + "\n"; f = rand_tree(r)
        cases.append({"name": f"random-{i:03d}", "gitignore": g, "files": f, "ignored": oracle(g, f)})
    json.dump(cases, open(os.path.join(os.path.dirname(__file__), "..", "gitignore_cases.json"), "w"), indent=1)
    print(len(cases), "cases;", sum(len(c["ignored"]) for c in cases), "ignored of", sum(len(c["files"]) for c in cases), "files")

main()
