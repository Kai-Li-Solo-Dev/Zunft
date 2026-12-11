# Using Zunft day to day

> **English** | [繁體中文](using-zunft.zh-TW.md)

## The right way to use it

1. **Go back and forth with the Maintainer on the map before any code exists.** Ask why different reference products are structured differently, which parts actually fit your needs, and what each unit must and must not do. The quality of this conversation sets the ceiling of the product.
2. **Watch, and interrupt.** If the Maintainer misreads you early, stop it then — don't wait for the pipeline. This is the single most important skill Zunft relies on.
3. **Read the signals Zunft raises**, even when you didn't stop anything:
   - the same keypoint failing **twice in a row**;
   - the Architect revising the **same design twice** (`check-design` or a KP2b audit `FLAG` keeps sending it back);
   - the Builder needing many sends for one function (`zunft py <unit>` counts them);
   - a complexity drift warning after the build, or a failure the board attributes to `MAINTAINER` or `ARCHITECT`;
   - the per-unit `audit_report.md` and the final report.

   Each of these usually means **the map or spec is wrong**, not the code.
4. **Fix upstream, then rebuild.** Correct `structure_map.md` / `spec.md`, delete the generated code, and rebuild. Don't patch the output by hand.

## Where Zunft Fits (80/20 Cooperative Mode)

Zunft is designed to sit **underneath** your existing AI tools and repositories, not replace your whole workflow:

- **Keep your fast 80% lane** (prototypes, UI, thin I/O shells, live ops) moving fast — lock existing codebases with **`zunft scope`** (per-worktree allow/forbid boundary, `FLAG` audit log, `BLOCK` commit rejection + desktop alert) so agents cannot silently modify neighbor files.
- **Run KP1–KP4 on the 20% load-bearing core** (pure business logic, parsers, pricing, state machines, guards) so those units stay permanently low-complexity and replaceable.
- **Add a stateless system-level Overall Auditor at two high-leverage checkpoints** via `[models.gate]` (e.g. read-only Claude in `command` mode — checks overall fit and major problems, never rewrite proposals):
  - **`zunft gate map <product_dir>`** before KP1 (`PASS / BLOCK`, optional non-blocking notes) to check whether `structure_map.md` fits its Usage without major structural problems.
  - **`zunft gate diff <product_dir>`** before PR/wrap-up (`PASS / FAIL / UNSURE`) to check cross-file changes against `structure_map.md`, `[guard]` (`strict`/`shell`) layers, and active `scope` rules.

## More Tools

- **`zunft rules`** — declare per-path strictness (`strict`, `guarded`, `shell`, `sandbox`) without Zunft imposing an architecture. Templates: [`templates/structure-map/`](../templates/structure-map/).
- **`zunft board`** — zero-dependency web dashboard for products, units and pipeline status. `--lan` exposes it to your phone (token auth on by default). Its core was itself built with Zunft.
- **`zunft lang en | zh-TW`** — switch CLI and board language.
