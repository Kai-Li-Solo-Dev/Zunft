// Plans a note rename (title change). Pure: validates and computes paths; no writes.
// Body rewriting is done by the Rust engine (`rename-body`); see io/vault.ts.

import type { NoteRecord } from "./types.ts";
import { byCodeUnit, normalizeKey } from "./normalize.ts";
import { createResolver } from "./graph.ts";

export class RenameRefusal extends Error {
  constructor(message: string) {
    super(message);
    this.name = "RenameRefusal";
  }
}

export interface PathFormLink {
  readonly source: string;
  readonly target: string;
  readonly line: number;
}

export interface RenamePlan {
  readonly oldPath: string;
  readonly newPath: string;
  readonly oldTitle: string;
  readonly newTitle: string;
  /** Notes with a title-form link to the old title; their links are rewritten. */
  readonly affectedNotes: readonly string[];
  /** Links that point at the note by path. They are NOT rewritten and will break. */
  readonly pathFormLinks: readonly PathFormLink[];
}

export function planRename(
  notes: readonly NoteRecord[],
  oldTitle: string,
  newTitle: string,
): RenamePlan {
  const newName = newTitle.trim();
  if (newName === "") throw new RenameRefusal("new title is empty");
  const forbidden = /[\[\]|#\/\\\r\n]/.exec(newName);
  if (forbidden !== null) {
    throw new RenameRefusal(`new title contains forbidden character ${JSON.stringify(forbidden[0])}`);
  }

  const oldKey = normalizeKey(oldTitle);
  const matches = notes.filter((n) => normalizeKey(n.title) === oldKey);
  if (matches.length === 0) throw new RenameRefusal(`no note titled "${oldTitle}"`);
  if (matches.length > 1) {
    const paths = matches.map((n) => n.path).sort(byCodeUnit).join(", ");
    throw new RenameRefusal(`title "${oldTitle}" is ambiguous: ${paths}`);
  }
  const target = matches[0];

  const slash = target.path.lastIndexOf("/");
  const dir = slash < 0 ? "" : target.path.slice(0, slash + 1);
  const newPath = `${dir}${newName}.md`;
  const newKey = normalizeKey(newName);
  const clash = notes.find(
    (n) => n !== target && (normalizeKey(n.title) === newKey || normalizeKey(n.path) === normalizeKey(newPath)),
  );
  if (clash !== undefined) throw new RenameRefusal(`"${newName}" already exists as ${clash.path}`);

  const sorted = [...notes].sort((a, b) => byCodeUnit(a.path, b.path));
  const resolve = createResolver(sorted);
  const affectedNotes: string[] = [];
  const pathFormLinks: PathFormLink[] = [];
  for (const note of sorted) {
    let affected = false;
    for (const link of note.links) {
      const titleForm = normalizeKey(link.target) === oldKey;
      if (titleForm) {
        affected = true;
      } else if (resolve(link.target) === target.path) {
        pathFormLinks.push({ source: note.path, target: link.target, line: link.line });
      }
    }
    if (affected) affectedNotes.push(note.path);
  }

  return {
    oldPath: target.path,
    newPath,
    oldTitle: target.title,
    newTitle: newName,
    affectedNotes,
    pathFormLinks,
  };
}
