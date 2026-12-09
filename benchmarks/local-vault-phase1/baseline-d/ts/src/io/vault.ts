// Disk writes for a rename plan. Computes every rewrite before touching the disk.

import { existsSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";

import type { RenamePlan } from "../core/rename-plan.ts";
import type { VaultIndex } from "../core/types.ts";
import { rewriteBody } from "./engine.ts";

export interface RenameResult {
  readonly rewrittenNotes: readonly string[];
  readonly replacements: number;
  readonly renamedTo: string;
}

export function applyRename(vaultDir: string, index: VaultIndex, plan: RenamePlan): RenameResult {
  const newAbs = join(vaultDir, plan.newPath);
  if (existsSync(newAbs)) throw new Error(`refusing to overwrite ${plan.newPath}`);

  const pending: { path: string; content: string; count: number }[] = [];
  for (const note of index.notes) {
    const rewritten = rewriteBody(note.body, plan.oldTitle, plan.newTitle);
    if (rewritten.replacements > 0) {
      pending.push({ path: note.path, content: rewritten.body, count: rewritten.replacements });
    }
  }

  for (const write of pending) {
    writeFileSync(join(vaultDir, write.path), write.content, "utf8");
  }
  renameSync(join(vaultDir, plan.oldPath), newAbs);

  return {
    rewrittenNotes: pending.map((p) => p.path),
    replacements: pending.reduce((sum, p) => sum + p.count, 0),
    renamedTo: plan.newPath,
  };
}
