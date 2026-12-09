# mini line counter (Go + Rust + TypeScript, std-only)

A small `tokei`-like tool split across three languages, each using only its
standard library:

| Stage | Language | Path | Role |
|---|---|---|---|
| 1 | Go | `go/ignore` (+ `go/cmd/locfilter`) | walk a directory, apply the root `.gitignore`, print kept paths |
| 2 | Rust | `rust/src/lib.rs` (+ `rust/src/main.rs`) | classify each line as blank / comment / code, print TSV |
| 3 | TypeScript | `ts/aggregate.ts` (+ `ts/main.ts`) | aggregate by language, code-share %, sorted report |

```
locfilter DIR | loccount DIR | node --experimental-strip-types ts/main.ts
```

TSV contract between Rust and TS (one line per file):
`language<TAB>lines<TAB>code<TAB>comments<TAB>blanks<TAB>path`

## Usage

```sh
./run.sh [dir] [--json]   # builds into ./build/bin, then runs the pipeline
./test_all.sh             # Go + Rust + TS unit tests, then the e2e check
```

Individual suites:

```sh
(cd go && go test ./...)
(cd rust && cargo test --offline)
node --experimental-strip-types --test ts/aggregate.test.ts
./e2e/test.sh
```

## Notes

- Only the `.gitignore` at the scanned root is read (nested `.gitignore`
  files, `.git/info/exclude` and global excludes are not); `.git/` is always skipped.
- A line containing both code and a comment counts as code. Whitespace-only
  lines are blanks, even inside a block comment.
- Rust strings may span lines; for other languages an unterminated string
  ends at end of line. Python docstrings count as code.
- Code share uses integer basis points split with the largest-remainder
  method, so the per-language percentages always add up to exactly 100.00%.
- The e2e fixture stores its ignore file as `e2e/fixture/dot-gitignore` so
  this repository's git does not drop the fixture's "ignored" files;
  `e2e/test.sh` copies the fixture to `build/` and renames it.
