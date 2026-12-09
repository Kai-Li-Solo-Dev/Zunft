"""Adapter for group D (Haiku). Calls D's own Rust functions (via a harness bin built in a temp copy of its crate)
and D's own TypeScript graph/search/stats over D's own `notes-engine index` output. Format translation only."""
import json, os, shutil, subprocess, sys, tempfile, pathlib
SRC = os.environ.get("D_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../baseline-d"))
suite = sys.argv[1]; cases = json.load(sys.stdin); work = tempfile.mkdtemp()
def build():
    crate = os.path.join(work, "rust"); shutil.copytree(os.path.join(SRC, "rust"), crate, ignore=shutil.ignore_patterns("target"))
    os.makedirs(os.path.join(crate, "src", "bin"), exist_ok=True)
    open(os.path.join(crate, "src", "bin", "harness.rs"), "w").write(r'''
use std::fs;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (mode, dir, n): (&str, &str, usize) = (&a[1], &a[2], a[3].parse().unwrap());
    for i in 0..n {
        let src = fs::read_to_string(format!("{}/{}.md", dir, i)).unwrap();
        let out = match mode {
            "render" => notes_engine::markdown::render_markdown(&src),
            "extract" => {
                let mut s = String::new();
                for l in notes_engine::links::extract_wikilinks(&src) {
                    let disp = l.alias.clone().unwrap_or(l.target.clone());
                    s.push_str(&format!("L\t{}\t{}\n", l.target, disp));
                }
                for t in notes_engine::links::extract_tags(&src) { s.push_str(&format!("T\t{}\n", t.name)); }
                s
            }
            _ => {
                let old = fs::read_to_string(format!("{}/{}.old", dir, i)).unwrap();
                let new = fs::read_to_string(format!("{}/{}.new", dir, i)).unwrap();
                match notes_engine::rename::rename_wikilinks(&src, &old, &new) { Ok(o) => o.body, Err(e) => format!("\u{0}ERROR {:?}", e) }
            }
        };
        fs::write(format!("{}/{}.out", dir, i), out).unwrap();
    }
}
''')
    p = subprocess.run(["cargo", "build", "--offline", "-q", "--bins"], cwd=crate, capture_output=True, text=True)
    if p.returncode: sys.exit("cargo build failed: " + p.stderr[-2000:])
    return os.path.join(crate, "target", "debug")
def rust(mode, items):
    bindir = build(); d = os.path.join(work, "io"); os.makedirs(d)
    for i, it in enumerate(items):
        open(f"{d}/{i}.md", "w").write(it[0])
        if mode == "rename": open(f"{d}/{i}.old", "w").write(it[1]); open(f"{d}/{i}.new", "w").write(it[2])
    subprocess.run([f"{bindir}/harness", mode, d, str(len(items))], check=True)
    return [open(f"{d}/{i}.out").read() for i in range(len(items))], bindir
out = []
try:
    if suite == "render":
        res, _ = rust("render", [(c["markdown"],) for c in cases]); out = [{"html": h} for h in res]
    elif suite == "extract":
        res, _ = rust("extract", [(c["markdown"],) for c in cases])
        for r in res:
            ls = [l.split("\t") for l in r.splitlines()]
            out.append({"links": [[x[1], x[2]] for x in ls if x[0] == "L"], "tags": [x[1] for x in ls if x[0] == "T"]})
    elif suite == "rename":
        items, idx = [], []
        for ci, c in enumerate(cases):
            for t, b in c["notes"].items(): items.append((b, c["old"], c["new"])); idx.append((ci, t))
        res, _ = rust("rename", items)
        out = [{"notes": {}} for _ in cases]
        for (ci, t), body in zip(idx, res):
            out[ci]["notes"][t] = body if not body.startswith("\0ERROR") else None
    else:
        bindir = build()
        for ci, c in enumerate(cases):
            vd = os.path.join(work, f"vault{ci}"); os.makedirs(vd)
            for t, b in c["notes"].items(): open(os.path.join(vd, t + ".md"), "w").write(b)
            c["dir"] = vd
        h = os.path.join(work, "h.ts"); inp = os.path.join(work, "in.json"); json.dump(cases, open(inp, "w"))
        core = pathlib.Path(SRC, "ts", "src")
        open(h, "w").write(f'''
import {{ readFileSync }} from "node:fs";
import {{ loadIndex }} from {json.dumps(str(core / "io/engine.ts"))};
import {{ buildGraph }} from {json.dumps(str(core / "core/graph.ts"))};
import {{ search }} from {json.dumps(str(core / "core/search.ts"))};
import {{ computeStats }} from {json.dumps(str(core / "core/stats.ts"))};
const T = (p: string) => p.replace(/\\.md$/i, "");
const cs = JSON.parse(readFileSync({json.dumps(inp)}, "utf8"));
const out = cs.map((c: any) => {{ try {{
  const notes = loadIndex(c.dir).notes; const g = buildGraph(notes); const st = computeStats(g);
  const outgoing: any = {{}}, backlinks: any = {{}};
  for (const n of notes) {{
    outgoing[T(n.path)] = [...new Set((g.outgoing.get(n.path) ?? []).filter((l: any) => l.target).map((l: any) => T(l.target)))];
    backlinks[T(n.path)] = (g.backlinks.get(n.path) ?? []).map(T);
  }}
  const s: any = {{}}; for (const q of c.queries) s[q] = search(notes, q).map((h: any) => T(h.path));
  const tf: any = {{}}; for (const t of c.tags) tf[t] = search(notes, "", {{ tag: t }}).map((h: any) => T(h.path));
  const tags: any = {{}}; for (const x of st.tagCounts) tags[x.tag] = x.notes;
  return {{ outgoing, backlinks, orphans: g.orphans.map(T), broken: g.broken.map((b: any) => [T(b.source), b.target]),
           note_count: st.noteCount, tags, search: s, tagfilter: tf }};
}} catch (e: any) {{ return {{ error: String(e?.message ?? e) }}; }} }});
console.log(JSON.stringify(out));
''')
        p = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", h], capture_output=True, text=True,
                           env=dict(os.environ, NOTES_ENGINE_BIN=os.path.join(bindir, "notes-engine")))
        if p.returncode: sys.exit("ts harness failed: " + p.stderr[-2000:])
        out = json.loads(p.stdout)
    print(json.dumps(out))
finally:
    shutil.rmtree(work, ignore_errors=True)
