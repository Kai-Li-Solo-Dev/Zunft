// End-to-end driver: local folder of .md -> Rust engine -> JSON -> TS views.
//
// Usage: node --experimental-strip-types ts/src/cli.ts <command> <vault> [...]
//   render    <vault> <note> [--page]      HTML of one note (wiki-links resolved)
//   backlinks <vault> <note>               backlinks / outgoing / broken links
//   graph     <vault>                      full link index as JSON
//   search    <vault> <query...> [--tag T] ranked full-text search ("#tag" in query works too)
//   stats     <vault>                      vault summary
//   rename    <vault> <old> <new> [--write] rename a note and rewrite references (dry-run by default)
// Add --json to backlinks/search/stats/rename for machine-readable output.

import { pathToFileURL } from "node:url";
import { buildIndex, createResolver, findNote } from "./graph.ts";
import { search } from "./search.ts";
import { vaultStats } from "./stats.ts";
import { formatBacklinks, formatSearch, formatStats, renderPage, resolveHtmlLinks } from "./view.ts";
import { planRename } from "./rename.ts";
import { computeRename, defaultBinaryPath, parseVault } from "./engine.ts";
import { applyFileOps } from "./fsio.ts";

export interface CliResult {
  code: number;
  stdout: string;
  stderr: string;
}

const USAGE = `usage: cli.ts <render|backlinks|graph|search|stats|rename> <vault> [args] [--json] [--page] [--tag T] [--write]\n`;

interface Args {
  positional: string[];
  flags: Set<string>;
  tags: string[];
}

function parseArgs(argv: string[]): Args {
  const positional: string[] = [];
  const flags = new Set<string>();
  const tags: string[] = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--tag") tags.push(argv[++i] ?? "");
    else if (a.startsWith("--")) flags.add(a.slice(2));
    else positional.push(a);
  }
  return { positional, flags, tags };
}

const json = (v: unknown) => JSON.stringify(v, null, 2) + "\n";

/** Runs the CLI and returns its output instead of printing (testable). */
export function main(argv: string[], bin: string = defaultBinaryPath()): CliResult {
  const { positional, flags, tags } = parseArgs(argv);
  const [cmd, vault, ...rest] = positional;
  if (!cmd || !vault) return { code: 2, stdout: "", stderr: USAGE };
  try {
    const notes = parseVault(vault, bin).notes;
    const index = buildIndex(notes);
    const resolve = createResolver(notes);
    const needNote = () => {
      const q = rest.join(" ");
      const n = findNote(notes, q);
      if (!n) throw new Error(`note not found: ${q}`);
      return n;
    };
    switch (cmd) {
      case "render": {
        const n = needNote();
        const titles = Object.fromEntries(notes.map((x) => [x.path, x.title]));
        const out = flags.has("page") ? renderPage(n, index, resolve, titles) : resolveHtmlLinks(n.html, resolve);
        return { code: 0, stdout: out, stderr: "" };
      }
      case "backlinks": {
        const n = needNote();
        if (flags.has("json")) {
          const broken = index.broken.filter((b) => b.source === n.path);
          return { code: 0, stdout: json({ path: n.path, backlinks: index.backlinks[n.path], outgoing: index.outgoing[n.path], broken }), stderr: "" };
        }
        return { code: 0, stdout: formatBacklinks(n, index), stderr: "" };
      }
      case "graph":
        return { code: 0, stdout: json(index), stderr: "" };
      case "search": {
        const hits = search(notes, rest.join(" "), { tags });
        return { code: 0, stdout: flags.has("json") ? json(hits) : formatSearch(hits), stderr: "" };
      }
      case "stats": {
        const s = vaultStats(notes, index);
        return { code: 0, stdout: flags.has("json") ? json(s) : formatStats(s, index), stderr: "" };
      }
      case "rename": {
        if (rest.length !== 2) return { code: 2, stdout: "", stderr: USAGE };
        const result = computeRename(vault, rest[0], rest[1], bin);
        const plan = planRename(notes, result);
        const write = flags.has("write");
        if (write) applyFileOps(vault, plan.ops);
        if (flags.has("json")) return { code: 0, stdout: json({ applied: write, ...plan }), stderr: "" };
        const lines = [`${write ? "Applied" : "Dry run"}: ${plan.replacements} reference(s) in ${result.changes.length} note(s)`];
        for (const op of plan.ops) lines.push(op.kind === "write" ? `  write ${op.path}` : `  move  ${op.from} -> ${op.to}`);
        if (!write) lines.push("(use --write to apply)");
        return { code: 0, stdout: lines.join("\n") + "\n", stderr: "" };
      }
      default:
        return { code: 2, stdout: "", stderr: USAGE };
    }
  } catch (e) {
    return { code: 1, stdout: "", stderr: `error: ${(e as Error).message}\n` };
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const r = main(process.argv.slice(2));
  process.stdout.write(r.stdout);
  process.stderr.write(r.stderr);
  process.exitCode = r.code;
}
