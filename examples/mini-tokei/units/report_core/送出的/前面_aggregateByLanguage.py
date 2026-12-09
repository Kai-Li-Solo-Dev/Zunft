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
