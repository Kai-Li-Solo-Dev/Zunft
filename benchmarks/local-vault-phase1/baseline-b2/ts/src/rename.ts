// Turns an engine rename result into an explicit list of file operations.
// Pure: applying the plan is the job of fsio.ts (or a future sync layer).

import type { ParsedNote, RenameResult } from "./types.ts";
import { findNote } from "./graph.ts";
import { normalizeTitle } from "./normalize.ts";

export type FileOp =
  | { kind: "write"; path: string; content: string }
  | { kind: "move"; from: string; to: string };

export interface RenamePlan {
  ops: FileOp[];
  /** Path of the renamed note itself, or null if no note had the old title. */
  renamedFrom: string | null;
  renamedTo: string | null;
  /** Total wiki-link references rewritten. */
  replacements: number;
}

/**
 * Plans a rename: rewrite every changed body in place, then move the renamed
 * note (if it exists) to `<same folder>/<new title>.md`.
 * Throws if another note already occupies the destination.
 */
export function planRename(notes: readonly ParsedNote[], result: RenameResult): RenamePlan {
  const ops: FileOp[] = result.changes.map((c) => ({ kind: "write", path: c.path, content: c.body }));
  const replacements = result.changes.reduce((s, c) => s + c.replacements, 0);
  const note = findNote(notes, result.old);
  if (note === null) return { ops, renamedFrom: null, renamedTo: null, replacements };
  const dir = note.path.includes("/") ? note.path.slice(0, note.path.lastIndexOf("/") + 1) : "";
  const to = `${dir}${result.new.trim()}.md`;
  if (to !== note.path) {
    const clash = notes.find((n) => n.path !== note.path && normalizeTitle(n.path) === normalizeTitle(to));
    if (clash) throw new Error(`cannot rename: ${clash.path} already exists`);
    ops.push({ kind: "move", from: note.path, to });
  }
  return { ops, renamedFrom: note.path, renamedTo: to, replacements };
}
