// Bridge to the Rust `notes-engine` binary: Rust -> JSON -> TypeScript.

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { ParsedVault, RenameResult } from "./types.ts";

const ENGINE_DIR = resolve(dirname(fileURLToPath(import.meta.url)), "../../engine");

/** `$NOTES_ENGINE_BIN`, else the release build, else the debug build. */
export function defaultBinaryPath(): string {
  if (process.env.NOTES_ENGINE_BIN) return process.env.NOTES_ENGINE_BIN;
  const exe = process.platform === "win32" ? "notes-engine.exe" : "notes-engine";
  const release = join(ENGINE_DIR, "target/release", exe);
  return existsSync(release) ? release : join(ENGINE_DIR, "target/debug", exe);
}

/** Builds the engine with cargo (offline) if the binary is missing. */
export function ensureEngineBuilt(bin: string = defaultBinaryPath()): string {
  if (!existsSync(bin)) {
    execFileSync("cargo", ["build", "--offline", "--quiet"], { cwd: ENGINE_DIR, stdio: "inherit" });
  }
  return existsSync(bin) ? bin : defaultBinaryPath();
}

function run(bin: string, args: string[], input?: string): string {
  try {
    return execFileSync(bin, args, { encoding: "utf8", input, maxBuffer: 512 * 1024 * 1024, stdio: ["pipe", "pipe", "pipe"] });
  } catch (e) {
    const err = e as { stderr?: string; message: string };
    throw new Error(`notes-engine ${args[0]} failed: ${(err.stderr ?? "").trim() || err.message}`);
  }
}

/** Parses every `.md` file under `dir`. */
export function parseVault(dir: string, bin: string = defaultBinaryPath()): ParsedVault {
  return JSON.parse(run(bin, ["parse", dir])) as ParsedVault;
}

/** Computes (without writing) the body rewrites for a rename. */
export function computeRename(dir: string, oldTitle: string, newTitle: string, bin: string = defaultBinaryPath()): RenameResult {
  return JSON.parse(run(bin, ["rename", dir, oldTitle, newTitle])) as RenameResult;
}

/** Renders a Markdown string to HTML. */
export function renderMarkdown(src: string, bin: string = defaultBinaryPath()): string {
  return run(bin, ["render"], src);
}
