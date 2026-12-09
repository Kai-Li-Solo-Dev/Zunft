// Pure Node.js-native TypeScript aggregator and report formatter.
// Uses only erasable type syntax so it runs with `node --experimental-strip-types`.

/** One counted file, as produced by count_core. */
export interface FileStat {
  path?: string;
  language: string;
  blanks: number;
  comments: number;
  code: number;
  lines: number;
}

/** Per-language aggregate. code_share_bps is this language's share of all
 * code lines in integer basis points (10000 = 100.00%). */
export interface LanguageSummary {
  language: string;
  files: number;
  code: number;
  comments: number;
  blanks: number;
  lines: number;
  code_share_bps: number;
}

export interface Totals {
  files: number;
  code: number;
  comments: number;
  blanks: number;
  lines: number;
}

/** Plain code-unit comparison: deterministic and locale-independent. */
function compareNames(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

/** Integer basis points, rounded half up; 0 when total is 0. */
export function shareBps(part: number, total: number): number {
  if (total <= 0) return 0;
  return Math.floor((part * 10000 * 2 + total) / (2 * total));
}

/** Format basis points as "XX.XX%". */
export function formatPercent(bps: number): string {
  const whole = Math.floor(bps / 100);
  const frac = bps % 100;
  return `${whole}.${String(frac).padStart(2, "0")}%`;
}

/** Group files by language, compute code shares, and sort by code lines
 * descending with ties broken by language name ascending. */
export function aggregateByLanguage(files: readonly FileStat[]): LanguageSummary[] {
  const byLang = new Map<string, LanguageSummary>();
  for (const f of files) {
    let s = byLang.get(f.language);
    if (!s) {
      s = { language: f.language, files: 0, code: 0, comments: 0, blanks: 0, lines: 0, code_share_bps: 0 };
      byLang.set(f.language, s);
    }
    s.files += 1;
    s.code += f.code;
    s.comments += f.comments;
    s.blanks += f.blanks;
    s.lines += f.lines;
  }
  const out = [...byLang.values()];
  const totalCode = out.reduce((n, s) => n + s.code, 0);
  for (const s of out) s.code_share_bps = shareBps(s.code, totalCode);
  out.sort((a, b) => b.code - a.code || compareNames(a.language, b.language));
  return out;
}

/** Sum all language summaries into repository totals. */
export function computeTotals(summaries: readonly LanguageSummary[]): Totals {
  const t: Totals = { files: 0, code: 0, comments: 0, blanks: 0, lines: 0 };
  for (const s of summaries) {
    t.files += s.files;
    t.code += s.code;
    t.comments += s.comments;
    t.blanks += s.blanks;
    t.lines += s.lines;
  }
  return t;
}

const HEADERS = ["Language", "Files", "Lines", "Code", "Comments", "Blanks", "Code %"] as const;

/** Render a fixed-width summary table. The first column is left-aligned,
 * numeric columns are right-aligned. Ends with a newline. */
export function formatReport(summaries: readonly LanguageSummary[], totals: Totals = computeTotals(summaries)): string {
  const row = (name: string, r: Totals, pct: string): string[] => [
    name,
    String(r.files),
    String(r.lines),
    String(r.code),
    String(r.comments),
    String(r.blanks),
    pct,
  ];
  const body = summaries.map((s) => row(s.language, s, formatPercent(s.code_share_bps)));
  const total = row("Total", totals, totals.code > 0 ? formatPercent(10000) : formatPercent(0));
  const all = [[...HEADERS], ...body, total];
  const widths = HEADERS.map((_, i) => Math.max(...all.map((r) => r[i].length)));
  const fmt = (r: string[]): string =>
    r.map((cell, i) => (i === 0 ? cell.padEnd(widths[i]) : cell.padStart(widths[i]))).join("  ").trimEnd();
  const rule = "-".repeat(widths.reduce((a, b) => a + b, 0) + 2 * (widths.length - 1));
  const lines = [rule, fmt([...HEADERS]), rule];
  if (body.length === 0) lines.push("(no files)");
  else for (const r of body) lines.push(fmt(r));
  lines.push(rule, fmt(total), rule);
  return lines.join("\n") + "\n";
}

/** Validate untrusted JSON (e.g. count_core output) into FileStat[]. */
export function parseFileStats(json: string): FileStat[] {
  const data: unknown = JSON.parse(json);
  if (!Array.isArray(data)) throw new Error("expected a JSON array of file stats");
  return data.map((v, i) => {
    const o = v as Record<string, unknown>;
    if (typeof o !== "object" || o === null || typeof o.language !== "string") {
      throw new Error(`entry ${i}: missing string "language"`);
    }
    for (const k of ["blanks", "comments", "code", "lines"]) {
      const n = o[k];
      if (typeof n !== "number" || !Number.isInteger(n) || n < 0) {
        throw new Error(`entry ${i}: "${k}" must be a non-negative integer`);
      }
    }
    const f: FileStat = {
      language: o.language,
      blanks: o.blanks as number,
      comments: o.comments as number,
      code: o.code as number,
      lines: o.lines as number,
    };
    if (typeof o.path === "string") f.path = o.path;
    return f;
  });
}
