// I/O boundary: runs the Rust `vault-core` binary and parses its JSON output.

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { RenameResult, VaultData } from "./types.ts";
import { parseRenameJson, parseVaultJson } from "./contract.ts";

const RUST_DIR = resolve(dirname(fileURLToPath(import.meta.url)), "../../rust");
const EXE = process.platform === "win32" ? "vault-core.exe" : "vault-core";

/** Location of the Rust binary: $VAULT_CORE_BIN, else rust/target/{release,debug}/vault-core. */
export function findCoreBinary(): string {
  const fromEnv = process.env.VAULT_CORE_BIN;
  if (fromEnv) return fromEnv;
  for (const profile of ["release", "debug"]) {
    const p = join(RUST_DIR, "target", profile, EXE);
    if (existsSync(p)) return p;
  }
  throw new Error(
    `vault-core binary not found; build it with: cargo build --release --manifest-path ${join(RUST_DIR, "Cargo.toml")}`,
  );
}

function runCore(args: string[], input?: string): string {
  try {
    return execFileSync(findCoreBinary(), args, {
      encoding: "utf8",
      input,
      maxBuffer: 1024 * 1024 * 1024,
      stdio: ["pipe", "pipe", "pipe"],
    });
  } catch (err) {
    const e = err as { stderr?: string; message: string };
    throw new Error((e.stderr && e.stderr.trim()) || e.message);
  }
}

/** Read and parse every `.md` file under `dir` (via Rust). */
export function loadVault(dir: string): VaultData {
  return parseVaultJson(runCore(["parse", dir]));
}

/** Render a Markdown string to an HTML fragment (via Rust). */
export function renderMarkdown(markdown: string): string {
  return runCore(["render", "-"], markdown);
}

/** Rename a note and rewrite links across the vault (via Rust). */
export function renameNote(dir: string, oldTitle: string, newTitle: string, dryRun = false): RenameResult {
  const args = ["rename", dir, oldTitle, newTitle];
  if (dryRun) args.push("--dry-run");
  return parseRenameJson(runCore(args));
}
