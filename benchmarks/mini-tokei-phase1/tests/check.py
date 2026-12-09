"""Score one group's adapter against the three fixture sets.
Usage: python3 check.py <adapter command...>
Protocol: the adapter is run as `<cmd> <suite>` with a JSON list of cases on stdin and must print a JSON list of answers:
  gitignore: case {gitignore, files}        -> {"ignored": [paths]}
  count:     case {style, source}           -> {"lines", "blanks", "comments", "code"}
  agg:       case {files: [per-file counts]} -> {"languages": [{"language","blanks","comments","code","lines","share_bps"}]}
An answer may be {"error": "..."} if the implementation raised."""
import json, subprocess, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
cmd = sys.argv[1:]

def run(suite, cases):
    p = subprocess.run(cmd + [suite], input=json.dumps(cases), capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        print(f"[{suite}] adapter failed: {p.stderr.strip()[-800:]}"); return None
    return json.loads(p.stdout)

def report(suite, rows):
    hard = [r for r in rows if not r[1]]; pol = [r for r in rows if r[1]]
    for name, is_pol, ok, why in rows:
        if not ok: print(f"FAILED{' (policy)' if is_pol else ''} [{suite}] {name}: {why}")
    print(f"[{suite}] hard: {sum(r[2] for r in hard)}/{len(hard)} passed; policy: {sum(r[2] for r in pol)}/{len(pol)} passed")

# gitignore: one check per file
cases = json.load(open(os.path.join(HERE, "gitignore_cases.json")))
ans = run("gitignore", [{"gitignore": c["gitignore"], "files": c["files"]} for c in cases])
if ans is not None:
    rows = []
    for c, a in zip(cases, ans):
        got = set(a.get("ignored", [])) if "error" not in a else None
        for f in c["files"]:
            want = f in c["ignored"]
            ok = got is not None and ((f in got) == want)
            rows.append((f"{c['name']} :: {f}", False, ok, a.get("error") if got is None else f"want ignored={want}"))
    report("gitignore", rows)

# count
cases = json.load(open(os.path.join(HERE, "count_cases.json")))
ans = run("count", [{"style": c["style"], "source": c["source"]} for c in cases])
if ans is not None:
    rows = []
    for c, a in zip(cases, ans):
        got = {k: a.get(k) for k in ("lines", "blanks", "comments", "code")}
        rows.append((c["name"], c["policy"], got == c["expect"], f"want {c['expect']} got {a}"))
    report("count", rows)

# agg: order + totals + share within 1 bp
cases = json.load(open(os.path.join(HERE, "agg_cases.json")))
ans = run("agg", [{"files": c["files"]} for c in cases])
if ans is not None:
    rows = []
    for c, a in zip(cases, ans):
        exp = c["expect"]["languages"]
        if "error" in a:
            rows += [(c["name"] + s, False, False, a["error"]) for s in (" :: order", " :: totals", " :: share")]; continue
        got = a.get("languages", [])
        order_ok = [g.get("language") for g in got] == [e["language"] for e in exp]
        sums_ok = order_ok and all(all(g.get(k) == e[k] for k in ("blanks", "comments", "code", "lines")) for g, e in zip(got, exp))
        share_ok = order_ok and all(abs(float(g.get("share_bps", -99)) - e["share_bps_exact"]) <= 1.0 for g, e in zip(got, exp))
        rows.append((c["name"] + " :: order", False, order_ok, f"want {[e['language'] for e in exp]} got {[g.get('language') for g in got]}"))
        rows.append((c["name"] + " :: totals", False, sums_ok, "per-language totals differ"))
        rows.append((c["name"] + " :: share", False, share_ok, f"want {[round(e['share_bps_exact'],2) for e in exp]} got {[g.get('share_bps') for g in got]}"))
    report("agg", rows)
