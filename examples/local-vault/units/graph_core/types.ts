export interface ParsedNote {
  key: string;
  title: string;
  links: string[];
  tags: string[];
}

export interface VaultGraph {
  outgoing: Record<string, string[]>;
  backlinks: Record<string, string[]>;
}

export interface BrokenLink {
  source: string;
  target: string;
}

export interface VaultSummary {
  note_count: number;
  link_count: number;
  broken_link_count: number;
  orphan_count: number;
  tag_counts: Record<string, number>;
}
