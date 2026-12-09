"""Aggregation fixtures. Input: per-file counts. Expected: per-language totals sorted by code desc, then language name asc.
Code share is checked as basis points against the exact value code*10000/total_code with a tolerance of 1 bp
(the request allows integer bps or "XX.XX%", and does not fix the rounding rule)."""
import json, random
def f(lang, b, c, code, path=None):
    return {"path": path or f"{lang.lower()}/{random.random():.6f}", "language": lang, "blanks": b, "comments": c, "code": code, "lines": b + c + code}
def expect(files):
    agg = {}
    for x in files:
        a = agg.setdefault(x["language"], {"language": x["language"], "files": 0, "blanks": 0, "comments": 0, "code": 0, "lines": 0})
        a["files"] += 1
        for k in ("blanks", "comments", "code", "lines"): a[k] += x[k]
    rows = sorted(agg.values(), key=lambda a: (-a["code"], a["language"]))
    tot = sum(a["code"] for a in rows)
    for a in rows: a["share_bps_exact"] = (a["code"] * 10000 / tot) if tot else 0.0
    return {"languages": rows, "total": {k: sum(a[k] for a in rows) for k in ("files", "blanks", "comments", "code", "lines")}}
random.seed(7)
CASES = []
def add(name, files): CASES.append({"name": name, "files": files, "expect": expect(files)})
add("single language", [f("Rust", 1, 2, 10), f("Rust", 0, 0, 5)])
add("sort by code desc", [f("Go", 0, 0, 5), f("Rust", 0, 0, 50), f("TypeScript", 0, 0, 20)])
add("tie broken by name", [f("Python", 1, 1, 30), f("C", 0, 0, 30), f("Go", 0, 0, 30)])
add("thirds share", [f("A", 0, 0, 1), f("B", 0, 0, 1), f("C", 0, 0, 1)])
add("zero code total", [f("Markdown", 3, 0, 0), f("Text", 2, 0, 0)])
add("empty input", [])
add("one-sevenths", [f("A", 0, 0, 1), f("B", 0, 0, 6)])
for i in range(20):
    langs = random.sample(["C", "Go", "Python", "Rust", "Shell", "TypeScript", "TOML"], random.randint(1, 5))
    add(f"random-{i:02d}", [f(random.choice(langs), random.randint(0, 40), random.randint(0, 40), random.randint(0, 400)) for _ in range(random.randint(1, 12))])
json.dump(CASES, open("agg_cases.json", "w"), indent=1)
print(len(CASES), "aggregation cases")
