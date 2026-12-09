// Aggregation and report formatting for per-file line counts.
// Runs on Node.js 22+ with `--experimental-strip-types` (no npm packages).

/** Counts for one source file, as emitted by the Rust `loccount` binary. */
export interface FileStat {
  path: string;
  language: string;
  lines: number;
  code: number;
  comments: number;
  blanks: number;
}

export interface Totals {
  files: number;
  lines: number;
  code: number;
  comments: number;
  blanks: number;
}

/** Aggregated counts for one language. */
export interface LanguageSummary extends Totals {
  language: string;
  /** Share of total code lines, in basis points (10000 = 100.00%). */
  codeShareBp: number;
}

export interface Summary {
  /** Sorted by code lines descending, then language name ascending. */
  languages: LanguageSummary[];
  total: Totals;
}

const FIELDS = ["lines", "code", "comments", "blanks"] as const;

/**
 * Parses the TSV produced by `loccount`:
 * `language\tlines\tcode\tcomments\tblanks\tpath` per line.
 * Blank lines are skipped; malformed lines throw.
 */
export function parseTsv(text: string): FileStat[] {
  const out: FileStat[] = [];
  const rows = text.split("\n");
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i].replace(/\r$/, "");
    if (row.trim() === "") continue;
    const cols = row.split("\t");
    if (cols.length < 6) {
      throw new Error(`line ${i + 1}: expected 6 tab-separated columns, got ${cols.length}`);
    }
    const [language, ...rest] = cols;
    const nums = rest.slice(0, 4).map((s) => {
      if (!/^\d+$/.test(s)) throw new Error(`line ${i + 1}: invalid count ${JSON.stringify(s)}`);
      return Number(s);
    });
    const path = rest.slice(4).join("\t"); // paths may themselves contain tabs
    out.push({ language, path, lines: nums[0], code: nums[1], comments: nums[2], blanks: nums[3] });
  }
  return out;
}

/** Compares languages: code descending, then name ascending (code-point order). */
export function compareLanguages(a: LanguageSummary, b: LanguageSummary): number {
  if (a.code !== b.code) return b.code - a.code;
  return a.language < b.language ? -1 : a.language > b.language ? 1 : 0;
}

/**
 * Splits 10000 basis points across `values` proportionally using the
 * largest-remainder method, so the result always sums to exactly 10000
 * (or is all zeros when the total is 0). Ties in remainder go to the
 * earlier index.
 */
export function shareBasisPoints(values: number[]): number[] {
  const total = values.reduce((s, v) => s + v, 0);
  if (total === 0) return values.map(() => 0);
  const exact = values.map((v) => (v * 10000) / total);
  const bp = exact.map(Math.floor);
  let left = 10000 - bp.reduce((s, v) => s + v, 0);
  const order = exact
    .map((e, i) => ({ i, rem: e - Math.floor(e) }))
    .sort((x, y) => y.rem - x.rem || x.i - y.i);
  for (let k = 0; left > 0; k++, left--) bp[order[k].i]++;
  return bp;
}

/** Aggregates per-file stats by language. */
export function aggregate(stats: FileStat[]): Summary {
  const byLang = new Map<string, LanguageSummary>();
  const total: Totals = { files: 0, lines: 0, code: 0, comments: 0, blanks: 0 };
  for (const s of stats) {
    let l = byLang.get(s.language);
    if (!l) {
      l = { language: s.language, files: 0, lines: 0, code: 0, comments: 0, blanks: 0, codeShareBp: 0 };
      byLang.set(s.language, l);
    }
    l.files++;
    total.files++;
    for (const f of FIELDS) {
      l[f] += s[f];
      total[f] += s[f];
    }
  }
  const languages = [...byLang.values()].sort(compareLanguages);
  const bps = shareBasisPoints(languages.map((l) => l.code));
  languages.forEach((l, i) => (l.codeShareBp = bps[i]));
  return { languages, total };
}

/** Formats basis points as a percentage string: 1234 -> "12.34%". */
export function formatPercent(bp: number): string {
  if (!Number.isInteger(bp) || bp < 0) throw new RangeError(`invalid basis points: ${bp}`);
  return `${Math.floor(bp / 100)}.${String(bp % 100).padStart(2, "0")}%`;
}

/** Renders a fixed-width text table for the summary. */
export function formatReport(summary: Summary): string {
  const header = ["Language", "Files", "Lines", "Code", "Comments", "Blanks", "Code %"];
  const row = (name: string, t: Totals, bp: number): string[] => [
    name,
    String(t.files),
    String(t.lines),
    String(t.code),
    String(t.comments),
    String(t.blanks),
    formatPercent(bp),
  ];
  const body = summary.languages.map((l) => row(l.language, l, l.codeShareBp));
  const totalBp = summary.total.code > 0 ? 10000 : 0;
  const footer = row("Total", summary.total, totalBp);
  const all = [header, ...body, footer];
  const widths = header.map((_, c) => Math.max(...all.map((r) => r[c].length)));
  const fmt = (r: string[]) =>
    r.map((cell, c) => (c === 0 ? cell.padEnd(widths[c]) : cell.padStart(widths[c]))).join("  ");
  const rule = "-".repeat(fmt(header).length);
  const lines = [rule, fmt(header), rule, ...body.map(fmt)];
  if (body.length === 0) lines.push("(no recognised source files)");
  lines.push(rule, fmt(footer), rule);
  return lines.join("\n") + "\n";
}
