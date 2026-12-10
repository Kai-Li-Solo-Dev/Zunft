export function buildVaultGraph(notes: ParsedNote[]): VaultGraph {
  if (!Array.isArray(notes) || notes.length === 0) throw new Error("notes must be a non-empty array");
  notes.forEach((n) => {
    const ok = [Boolean(n), typeof n === "object", typeof n?.key === "string", Boolean(n?.key), typeof n?.title === "string", Array.isArray(n?.links), Array.isArray(n?.tags)].every(Boolean);
    if (!ok) throw new Error("invalid note");
  });
  const keys = new Set(notes.map((n) => n.key));
  const outSets: Record<string, Set<string>> = Object.fromEntries(notes.map((n) => [n.key, new Set<string>()]));
  const backSets: Record<string, Set<string>> = Object.fromEntries(notes.map((n) => [n.key, new Set<string>()]));
  notes.forEach((n) => n.links.filter((l) => keys.has(l.normalized)).forEach((l) => { outSets[n.key].add(l.normalized); backSets[l.normalized].add(n.key); }));
  const outgoing = Object.fromEntries(Object.entries(outSets).map(([k, s]) => [k, [...s].sort()]));
  const backlinks = Object.fromEntries(Object.entries(backSets).map(([k, s]) => [k, [...s].sort()]));
  return { outgoing, backlinks };
}
