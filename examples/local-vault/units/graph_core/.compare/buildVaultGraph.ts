export function buildVaultGraph(notes: ParsedNote[]): VaultGraph {
  if (!Array.isArray(notes) || notes.length === 0) throw new Error("Invalid notes");
  const outgoing: Record<string, string[]> = {};
  const backSets: Record<string, Set<string>> = {};
  notes.forEach((n) => {
    const valid = [typeof n?.key === "string", Boolean(n?.key), typeof n?.title === "string", Array.isArray(n?.links), Array.isArray(n?.tags)].every(Boolean);
    if (!valid) throw new Error("Invalid note");
    outgoing[n.key] = [...new Set(n.links)].sort();
    backSets[n.key] = new Set();
  });
  Object.entries(outgoing).forEach(([src, targets]) => targets.forEach((t) => backSets[t]?.add(src)));
  const backlinks = Object.fromEntries(Object.entries(backSets).map(([k, s]) => [k, [...s].sort()]));
  return { outgoing, backlinks };
}
