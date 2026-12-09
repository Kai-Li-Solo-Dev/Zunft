export function aggregateByLanguage(files: FileCount[]): LangSummary[] {
  if (!Array.isArray(files)) throw new Error("files must be an array");
  const groups = new Map<string, LangSummary>();
  let totalCode = 0;
  for (const f of files) {
    const lang = String(f.language).trim();
    const nums = [f.blanks, f.comments, f.code, f.lines];
    const ok = [typeof f.language === "string", lang.length > 0, nums.every(Number.isInteger), Math.min(...nums) >= 0, f.lines === f.blanks + f.comments + f.code].every(Boolean);
    if (!ok) throw new Error("invalid file count");
    if (!groups.has(lang)) groups.set(lang, { language: lang, files: 0, blanks: 0, comments: 0, code: 0, lines: 0, code_share_bps: 0 });
    const cur = groups.get(lang)!;
    cur.files += 1; cur.blanks += f.blanks; cur.comments += f.comments; cur.code += f.code; cur.lines += f.lines;
    totalCode += f.code;
  }
  const scale = totalCode > 0 ? 10000 / totalCode : 0;
  const rows = [...groups.values()].map((s) => ({ ...s, code_share_bps: Math.round(s.code * scale) }));
  return rows.sort((a, b) => b.code !== a.code ? b.code - a.code : a.language.localeCompare(b.language));
}
