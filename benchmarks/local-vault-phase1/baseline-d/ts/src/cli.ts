// Thin CLI / view layer. Output is JSON (report, search, rename) or HTML (render).
//
//   node --experimental-strip-types ts/src/cli.ts report <vault>
//   node --experimental-strip-types ts/src/cli.ts search <vault> <query> [--tag T] [--limit N]
//   node --experimental-strip-types ts/src/cli.ts render <vault> <note-title-or-path>
//   node --experimental-strip-types ts/src/cli.ts rename <vault> <old-title> <new-title> [--dry-run]

import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { buildGraph, backlinksOf, createResolver } from "./core/graph.ts";
import { computeStats } from "./core/stats.ts";
import { search } from "./core/search.ts";
import { planRename } from "./core/rename-plan.ts";
import { loadIndex } from "./io/engine.ts";
import { applyRename } from "./io/vault.ts";

const USAGE = `usage:
  cli.ts report <vault>
  cli.ts search <vault> <query> [--tag T] [--limit N]
  cli.ts render <vault> <note-title-or-path>
  cli.ts rename <vault> <old-title> <new-title> [--dry-run]`;

interface ParsedArgs {
  readonly positional: string[];
  readonly flags: Map<string, string | true>;
}

function parseArgs(args: readonly string[]): ParsedArgs {
  const positional: string[] = [];
  const flags = new Map<string, string | true>();
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === "--dry-run") {
      flags.set("dry-run", true);
    } else if (arg.startsWith("--")) {
      const value = args[i + 1];
      if (value === undefined) throw new Error(`missing value for ${arg}`);
      flags.set(arg.slice(2), value);
      i += 1;
    } else {
      positional.push(arg);
    }
  }
  return { positional, flags };
}

function requirePositional(args: readonly string[], count: number): string[] {
  if (args.length < count) throw new Error(USAGE);
  return args.slice(0, count);
}

function toJson(value: unknown): string {
  return JSON.stringify(value, null, 2);
}

export function runCli(argv: readonly string[]): string {
  const [command, ...rest] = argv;
  switch (command) {
    case "report": {
      const [vault] = requirePositional(rest, 1);
      const index = loadIndex(vault);
      const graph = buildGraph(index.notes);
      return toJson({
        stats: computeStats(graph),
        orphans: graph.orphans,
        broken: graph.broken,
        backlinks: Object.fromEntries(graph.notes.map((n) => [n.path, backlinksOf(graph, n.path)])),
      });
    }
    case "search": {
      const { positional, flags } = parseArgs(rest);
      const [vault, query] = requirePositional(positional, 2);
      const limitFlag = flags.get("limit");
      const limit = limitFlag === undefined ? undefined : Number(limitFlag);
      if (limit !== undefined && (!Number.isInteger(limit) || limit < 0)) {
        throw new Error("--limit must be a non-negative integer");
      }
      const tagFlag = flags.get("tag");
      const tag = typeof tagFlag === "string" ? tagFlag : undefined;
      const index = loadIndex(vault);
      return toJson(search(index.notes, query, { tag, limit }));
    }
    case "render": {
      const [vault, name] = requirePositional(rest, 2);
      const index = loadIndex(vault);
      const path = createResolver(index.notes)(name);
      const note = index.notes.find((n) => n.path === path);
      if (note === undefined) throw new Error(`no note matches "${name}"`);
      return note.html;
    }
    case "rename": {
      const { positional, flags } = parseArgs(rest);
      const [vault, oldTitle, newTitle] = requirePositional(positional, 3);
      const index = loadIndex(vault);
      const plan = planRename(index.notes, oldTitle, newTitle);
      if (flags.get("dry-run") === true) return toJson({ dryRun: true, plan });
      const result = applyRename(vault, index, plan);
      return toJson({ dryRun: false, plan, result });
    }
    default:
      throw new Error(USAGE);
  }
}

// Entry point when run directly (not when imported by tests).
const isMain = process.argv[1] !== undefined && fileURLToPath(import.meta.url) === resolve(process.argv[1]);
if (isMain) {
  try {
    process.stdout.write(`${runCli(process.argv.slice(2))}\n`);
  } catch (err) {
    process.stderr.write(`error: ${(err as Error).message}\n`);
    process.exitCode = 1;
  }
}
