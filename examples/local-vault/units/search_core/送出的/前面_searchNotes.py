export function filterByTag(notes: SearchableNote[], tag: string): SearchableNote[] {
  if (!Array.isArray(notes) || typeof tag !== "string") {
    throw new Error("Invalid arguments");
  }

  let normalizedTag = tag.trim();
  if (normalizedTag.startsWith("#")) {
    normalizedTag = normalizedTag.slice(1);
  }
  normalizedTag = normalizedTag.toLowerCase();

  if (normalizedTag === "") {
    return [];
  }

  return notes
    .filter((note) => note.tags.map((t) => t.toLowerCase()).includes(normalizedTag))
    .map((note) => ({ ...note }))
    .sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0));
}
