export interface WikiLink {
  target: string;
  display: string;
}

/** One note as emitted by the Rust `scan` command. */
export interface NoteRecord {
  path: string;
  title: string;
  key: string;
  body: string;
  html: string;
  links: WikiLink[];
  tags: string[];
}
