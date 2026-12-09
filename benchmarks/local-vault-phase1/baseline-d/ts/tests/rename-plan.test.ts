import { test } from "node:test";
import assert from "node:assert/strict";

import { planRename, RenameRefusal } from "../src/core/rename-plan.ts";
import { note } from "./helpers.ts";

const notes = [
  note("notes/Alpha.md"),
  note("Beta.md", { links: ["alpha"] }),
  note("notes/Gamma.md", { links: ["Alpha", "notes/Alpha", "Beta"] }),
];

test("plans a rename inside the same folder with affected notes", () => {
  const plan = planRename(notes, "alpha", "Alpha Two");
  assert.equal(plan.oldPath, "notes/Alpha.md");
  assert.equal(plan.newPath, "notes/Alpha Two.md");
  assert.deepEqual([...plan.affectedNotes], ["Beta.md", "notes/Gamma.md"]);
});

test("path-form links to the renamed note are reported, not silently ignored", () => {
  const plan = planRename(notes, "Alpha", "Alpha Two");
  assert.deepEqual([...plan.pathFormLinks], [{ source: "notes/Gamma.md", target: "notes/Alpha", line: 2 }]);
});

test("refuses empty, forbidden, missing, ambiguous and colliding titles", () => {
  assert.throws(() => planRename(notes, "Alpha", "  "), RenameRefusal);
  assert.throws(() => planRename(notes, "Alpha", "a|b"), RenameRefusal);
  assert.throws(() => planRename(notes, "Nope", "X"), /no note titled/);
  assert.throws(() => planRename(notes, "Beta", "alpha"), /already exists/);
  const dup = [...notes, note("other/Alpha.md")];
  assert.throws(() => planRename(dup, "Alpha", "Z"), /ambiguous/);
});
