// Public TypeScript API.
export type { ParsedNote, ParsedVault, RenameChange, RenameResult, WikiLink } from "./types.ts";
export { cmp, normalizeTitle } from "./normalize.ts";
export { buildIndex, createResolver, findNote, type BrokenLink, type Resolver, type VaultIndex } from "./graph.ts";
export { filterByTag, hasTag, parseQuery, search, type ParsedQuery, type SearchHit, type SearchOptions } from "./search.ts";
export { vaultStats, type TagCount, type VaultStats } from "./stats.ts";
export { formatBacklinks, formatSearch, formatStats, noteHref, renderPage, resolveHtmlLinks } from "./view.ts";
export { planRename, type FileOp, type RenamePlan } from "./rename.ts";
export { computeRename, defaultBinaryPath, ensureEngineBuilt, parseVault, renderMarkdown } from "./engine.ts";
export { applyFileOps } from "./fsio.ts";
export { main, type CliResult } from "./cli.ts";
