// Bridge to the Rust `notes-engine` binary. The only module that spawns processes.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import type { NoteRecord } from "./types.ts";

export const DEFAULT_BINARY = fileURLToPath(
  new URL("../../rust/target/debug/notes-engine", import.meta.url),
);

const MAX_BUFFER = 256 * 1024 * 1024;

/** Run `notes-engine scan <dir>` and return the parsed notes. */
export function scanVault(dir: string, binary: string = DEFAULT_BINARY): NoteRecord[] {
  const out = execFileSync(binary, ["scan", dir], { encoding: "utf8", maxBuffer: MAX_BUFFER });
  return (JSON.parse(out) as { notes: NoteRecord[] }).notes;
}

/** Render Markdown to HTML through the Rust engine. */
export function renderMarkdown(markdown: string, binary: string = DEFAULT_BINARY): string {
  return execFileSync(binary, ["render"], { input: markdown, encoding: "utf8", maxBuffer: MAX_BUFFER });
}

export interface RenameInputNote {
  path: string;
  body: string;
}

export interface RenameOutputNote extends RenameInputNote {
  replaced: number;
}

/** Rewrite `[[old]]` references in the given bodies. Returns every note with its replacement count. */
export function renameInNotes(
  notes: RenameInputNote[],
  oldTitle: string,
  newTitle: string,
  binary: string = DEFAULT_BINARY,
): RenameOutputNote[] {
  const payload = JSON.stringify({ notes: notes.map((n) => ({ path: n.path, body: n.body })) });
  const out = execFileSync(binary, ["rename", oldTitle, newTitle], {
    input: payload,
    encoding: "utf8",
    maxBuffer: MAX_BUFFER,
  });
  return (JSON.parse(out) as { notes: RenameOutputNote[] }).notes;
}
