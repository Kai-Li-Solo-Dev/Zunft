// Disk side effects, isolated so the core stays pure.

import { existsSync, mkdirSync, renameSync, writeFileSync } from "node:fs";
import { dirname, relative, resolve, sep } from "node:path";
import type { FileOp } from "./rename.ts";

function inside(root: string, rel: string): string {
  const abs = resolve(root, rel);
  const r = relative(resolve(root), abs);
  if (r === "" || r.startsWith("..") || r.split(sep)[0] === "..") throw new Error(`path escapes vault: ${rel}`);
  return abs;
}

/** Applies file operations under `root`, in order. */
export function applyFileOps(root: string, ops: readonly FileOp[]): void {
  for (const op of ops) {
    if (op.kind === "write") {
      writeFileSync(inside(root, op.path), op.content, "utf8");
    } else {
      const to = inside(root, op.to);
      if (existsSync(to)) throw new Error(`destination exists: ${op.to}`);
      mkdirSync(dirname(to), { recursive: true });
      renameSync(inside(root, op.from), to);
    }
  }
}
