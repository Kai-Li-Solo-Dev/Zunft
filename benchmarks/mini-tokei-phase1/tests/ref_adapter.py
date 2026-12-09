"""Reference adapter: git itself for gitignore, a small Python counter and aggregator. Used only to validate the fixtures."""
import json, sys, subprocess, tempfile, pathlib
suite = sys.argv[1]; cases = json.load(sys.stdin); out = []
def count(style, src):
    lines = src.split("\n")
    if lines and lines[-1] == "": lines = lines[:-1]
    lines = [l[:-1] if l.endswith("\r") else l for l in lines]
    res = {"lines": len(lines), "blanks": 0, "comments": 0, "code": 0}
    depth = 0
    for line in lines:
        if not line.strip(): res["blanks"] += 1; continue
        code = False; comment = depth > 0; i = 0; instr = False
        while i < len(line):
            ch, two = line[i], line[i:i+2]
            if depth > 0:
                if two == "*/": depth -= 1; i += 2; continue
                if style == "c_nested" and two == "/*": depth += 1; i += 2; continue
                i += 1; continue
            if instr:
                code = True
                if ch == "\\": i += 2; continue
                if ch == '"': instr = False
                i += 1; continue
            if ch.isspace(): i += 1; continue
            if style == "hash" and ch == "#": comment = True; break
            if style != "hash" and two == "//": comment = True; break
            if style != "hash" and two == "/*": depth += 1; comment = True; i += 2; continue
            if ch == '"': instr = True; code = True; i += 1; continue
            code = True; i += 1
        res["code" if code else "comments"] += 1
    return res
for c in cases:
    if suite == "count": out.append(count(c["style"], c["source"]))
    elif suite == "agg":
        agg = {}
        for f in c["files"]:
            a = agg.setdefault(f["language"], {"language": f["language"], "blanks": 0, "comments": 0, "code": 0, "lines": 0})
            for k in ("blanks", "comments", "code", "lines"): a[k] += f[k]
        rows = sorted(agg.values(), key=lambda a: (-a["code"], a["language"])); tot = sum(a["code"] for a in rows)
        for a in rows: a["share_bps"] = round(a["code"] * 10000 / tot) if tot else 0
        out.append({"languages": rows})
    else:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            for f in c["files"]:
                p = pathlib.Path(d, f); p.parent.mkdir(parents=True, exist_ok=True); p.write_text("x")
            pathlib.Path(d, ".gitignore").write_text(c["gitignore"])
            s = subprocess.run(["git", "-C", d, "status", "--porcelain=v1", "--ignored=matching", "--untracked-files=all"], capture_output=True, text=True).stdout
            ign = {l[3:].rstrip("/") for l in s.splitlines() if l.startswith("!! ")}
            out.append({"ignored": [f for f in c["files"] if any("/".join(f.split("/")[:i]) in ign for i in range(1, f.count("/") + 2))]})
print(json.dumps(out))
