// Validation of the Rust -> TypeScript JSON contract. Pure.

import type { NoteRecord, RenameResult, VaultData, WikiLinkRecord } from "./types.ts";

export class ContractError extends Error {}

function fail(path: string, expected: string): never {
  throw new ContractError(`invalid vault JSON at ${path}: expected ${expected}`);
}

function str(v: unknown, path: string): string {
  if (typeof v !== "string") fail(path, "string");
  return v;
}

function strOrNull(v: unknown, path: string): string | null {
  if (v !== null && typeof v !== "string") fail(path, "string or null");
  return v;
}

function obj(v: unknown, path: string): Record<string, unknown> {
  if (typeof v !== "object" || v === null || Array.isArray(v)) fail(path, "object");
  return v as Record<string, unknown>;
}

function arr(v: unknown, path: string): unknown[] {
  if (!Array.isArray(v)) fail(path, "array");
  return v;
}

function link(v: unknown, path: string): WikiLinkRecord {
  const o = obj(v, path);
  const line = o.line;
  if (typeof line !== "number" || !Number.isInteger(line) || line < 1) fail(`${path}.line`, "positive integer");
  return {
    target: str(o.target, `${path}.target`),
    key: str(o.key, `${path}.key`),
    heading: strOrNull(o.heading, `${path}.heading`),
    display: strOrNull(o.display, `${path}.display`),
    line,
  };
}

function note(v: unknown, path: string): NoteRecord {
  const o = obj(v, path);
  return {
    path: str(o.path, `${path}.path`),
    title: str(o.title, `${path}.title`),
    key: str(o.key, `${path}.key`),
    titleKey: str(o.titleKey, `${path}.titleKey`),
    body: str(o.body, `${path}.body`),
    html: str(o.html, `${path}.html`),
    links: arr(o.links, `${path}.links`).map((l, i) => link(l, `${path}.links[${i}]`)),
    tags: arr(o.tags, `${path}.tags`).map((t, i) => str(t, `${path}.tags[${i}]`)),
  };
}

/** Parse and validate `vault-core parse` output. */
export function parseVaultJson(text: string): VaultData {
  const root = obj(JSON.parse(text), "$");
  if (root.version !== 1) fail("$.version", "1");
  return { version: 1, notes: arr(root.notes, "$.notes").map((n, i) => note(n, `$.notes[${i}]`)) };
}

/** Parse and validate `vault-core rename` output. */
export function parseRenameJson(text: string): RenameResult {
  const o = obj(JSON.parse(text), "$");
  const renamed = o.renamed === null ? null : obj(o.renamed, "$.renamed");
  return {
    dryRun: o.dryRun === true,
    renamed: renamed && { from: str(renamed.from, "$.renamed.from"), to: str(renamed.to, "$.renamed.to") },
    changed: arr(o.changed, "$.changed").map((c, i) => {
      const co = obj(c, `$.changed[${i}]`);
      return { path: str(co.path, `$.changed[${i}].path`), replacements: Number(co.replacements) };
    }),
    totalReplacements: Number(o.totalReplacements),
  };
}
