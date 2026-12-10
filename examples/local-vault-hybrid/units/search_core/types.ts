export interface SearchableNote {
  key: string;
  title: string;
  body: string;
  tags: string[];
}

export interface SearchHit {
  key: string;
  title: string;
  score: number;
}
