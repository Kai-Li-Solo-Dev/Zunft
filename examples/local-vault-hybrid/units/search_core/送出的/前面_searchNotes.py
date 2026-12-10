export function filterByTag(notes: SearchableNote[], tag: string): SearchableNote[] {
    if (!Array.isArray(notes)) {
        throw new Error("notes must be an array");
    }
    if (typeof tag !== "string") {
        throw new Error("tag must be a string");
    }
    let normalized = tag.trim();
    if (normalized.startsWith("#")) {
        normalized = normalized.slice(1);
    }
    normalized = normalized.toLowerCase();
    if (normalized.length === 0) {
        return [];
    }
    const result = notes.filter(note => note.tags.some(t => t.toLowerCase() === normalized));
    result.sort((a, b) => {
        if (a.key < b.key) return -1;
        if (a.key > b.key) return 1;
        return 0;
    });
    return result;
}
