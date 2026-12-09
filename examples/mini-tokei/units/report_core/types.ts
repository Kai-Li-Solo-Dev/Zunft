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
