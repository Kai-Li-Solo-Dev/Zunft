// Bridge to the Rust binary. Runs `notes-engine` as a child process and parses its JSON.
// The binary path comes from NOTES_ENGINE_BIN, else rust/target/debug/notes-engine.

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import type { VaultIndex } from "../core/types.ts";

const here = dirname(fileURLToPath(import.meta.url));
const DEFAULT_BIN = resolve(here, "../../../rust/target/debug/notes-engine");

export function enginePath(): string {
  return process.env.NOTES_ENGINE_BIN ?? DEFAULT_BIN;
}

function runEngine(args: readonly string[], stdin = ""): string {
  const bin = enginePath();
  if (!existsSync(bin)) {
    throw new Error(`notes-engine binary not found at ${bin}; run: cargo build --manifest-path rust/Cargo.toml`);
  }
  return execFileSync(bin, [...args], {
    input: stdin,
    encoding: "utf8",
    maxBuffer: 512 * 1024 * 1024,
  });
}

/** Reads every .md file under `vaultDir` through the Rust engine. */
export function loadIndex(vaultDir: string): VaultIndex {
  return JSON.parse(runEngine(["index", vaultDir])) as VaultIndex;
}

/** Rewrites `[[oldTitle]]` references in one note body via the Rust engine. */
export function rewriteBody(
  body: string,
  oldTitle: string,
  newTitle: string,
): { body: string; replacements: number } {
  return JSON.parse(runEngine(["rename-body", oldTitle, newTitle], body)) as {
    body: string;
    replacements: number;
  };
}
