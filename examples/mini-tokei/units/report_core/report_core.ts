export interface FileCount {
  language: string;
  blanks: number;
  comments: number;
  code: number;
  lines: number;
}

export interface LangSummary {
  language: string;
  files: number;
  blanks: number;
  comments: number;
  code: number;
  lines: number;
  code_share_bps: number;
}

export interface RepoTotals {
  files: number;
  blanks: number;
  comments: number;
  code: number;
  lines: number;
  languages: number;
}

export function aggregateByLanguage(files: FileCount[]): LangSummary[] {
  if (!Array.isArray(files)) throw new Error("files must be an array");
  const groups = new Map<string, LangSummary>();
  let totalCode = 0;
  for (const f of files) {
    const lang = String(f.language).trim();
    const nums = [f.blanks, f.comments, f.code, f.lines];
    const ok = [typeof f.language === "string", lang.length > 0, nums.every(Number.isInteger), nums.every((n) => n >= 0), f.lines === f.blanks + f.comments + f.code].every(Boolean);
    if (!ok) throw new Error("invalid file count");
    if (!groups.has(lang)) groups.set(lang, { language: lang, files: 0, blanks: 0, comments: 0, code: 0, lines: 0, code_share_bps: 0 });
    const cur = groups.get(lang)!;
    cur.files += 1;
    cur.blanks += f.blanks;
    cur.comments += f.comments;
    cur.code += f.code;
    cur.lines += f.lines;
    totalCode += f.code;
  }
  const rows = [...groups.values()].map((s) => ({ ...s, code_share_bps: totalCode > 0 ? Math.round((s.code * 10000) / totalCode) : 0 }));
  return rows.sort((a, b) => (b.code !== a.code ? b.code - a.code : a.language.localeCompare(b.language)));
}

export function computeTotals(summaries: LangSummary[]): RepoTotals {
  let files = 0;
  let blanks = 0;
  let comments = 0;
  let code = 0;
  let lines = 0;
  for (const s of summaries) {
    files += s.files;
    blanks += s.blanks;
    comments += s.comments;
    code += s.code;
    lines += s.lines;
  }
  return {
    files,
    blanks,
    comments,
    code,
    lines,
    languages: summaries.length,
  };
}

export function formatReport(summaries: LangSummary[], totals: RepoTotals): string {
  const rows: string[] = [];
  rows.push("Language | Files | Code | Comments | Blanks | Share");
  for (const s of summaries) {
    rows.push(`${s.language} | ${s.files} | ${s.code} | ${s.comments} | ${s.blanks} | ${(s.code_share_bps / 100).toFixed(2) + "%"}`);
  }
  rows.push(`Total | ${totals.files} | ${totals.code} | ${totals.comments} | ${totals.blanks} | ${totals.code > 0 ? "100.00%" : "0.00%"}`);
  return rows.join("\n");
}
