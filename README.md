# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> **English** | [繁體中文](README.zh-TW.md)

**Zunft is a harness for human–AI collaboration, not for automation. It keeps an AI coding agent from quietly drifting away from what you meant, and makes the drift visible early enough for you to stop it.**

You and your AI agent (the *Maintainer*) agree on *what* the product is: a `structure_map.md` and short specs. Zunft then walks every unit through four fail-closed gates — design, cold audit, blind build, verified assembly. When the structure turns out to be wrong, you fix the map, throw the generated code away, and rebuild.

Works with Claude Code, Cursor, Codex, Antigravity, OpenCode or any agent that can run a CLI. Runs fully in the cloud (no GPU) or with small local models fine-tuned for it — the author's own [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA), not stock Gemma.

### Start Here: Docs & Evidence Map

| Looking for… | Read |
|---|---|
| **Why Zunft exists** (real origin story & honest complexity disclosure) | [`docs/origin-story.md`](docs/origin-story.md) |
| **Human-in-the-loop case studies & playbook** (Claude Code vs. Antigravity side-by-side, real stops & costs) | [`docs/case-studies/two-maintainers.md`](docs/case-studies/two-maintainers.md) · [`dogfood-precheck`](examples/dogfood-precheck/CASE_STUDY.md) · [`scope_core`](units/scope_core/CASE_STUDY.md) |
| **Controlled benchmarks** (including runs where Zunft lost) | [`benchmarks/`](benchmarks/) |
| **4-Keypoint spec & per-language complexity caps** | [`docs/pipeline-spec.md`](docs/pipeline-spec.md) |
| **Model slots** (Cloud API, subscription CLI `claude -p`, local LoRA, `[models.gate]`) | [`docs/models.md`](docs/models.md) |
| **Full source map of `zunft/`** | [`docs/harness-map.md`](docs/harness-map.md) |
| **Commercial license** (USD $299 one-time company-wide buyout) | [`COMMERCIAL-LICENSE.md`](COMMERCIAL-LICENSE.md) |

<!-- TODO: add a 20–30s GIF of `zunft board` walking one unit from KP1 to KP4 -->

---

## ⚠️ Read This First: Zunft Is Not an Autopilot

Most harnesses try to remove the human. **Zunft is deliberately the opposite.** The problem it targets is not "AI writes wrong code" — it is **expansion**: across many prototypes, an AI agent misreads intent a little at a time, aims for something "perfect", and stacks layer on layer until nobody can steer it. The hardest part is not fixing that drift; it is *noticing* it.

Zunft cannot notice it for you. What it does is make drift **show up**, so the person in the loop can catch it:

| Role | What they do |
|---|---|
| **You (the human)** | Decide what the product is. Question the map. **Press stop** when the Maintainer starts going wrong. |
| **Maintainer (your AI agent)** | Studies reference products, drafts `structure_map.md` and specs, drives the `zunft` CLI. Never hand-writes product code. |
| **The pipeline (Architect → Auditor → Builder)** | Executes the agreed map, unit by unit, and fails loudly when something doesn't fit. |

### The right way to use it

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

### Who it is for

**Zunft is not a tool for everyone.** It assumes the person in the loop brings two things:

- **Structural critical thinking:** cutting a problem apart and asking from the base what it really is, not
  treating the symptom. (In the [`precheck_all` rebuild](docs/case-studies/two-maintainers.md) the problem was not
  "this function is too long" but "language knowledge does not belong here".)
- **Programming sense:** knowing what grows in a codebase, where the boundaries are and what should not be mixed
  together. Not necessarily writing the code yourself.

With both, Zunft turns that judgment into gates every AI step must pass, every time. Missing either, it builds a
wrong map very neatly: every test green, cut in the wrong place.

Zunft does not supply judgment, and its gates only check what they measure: a green run means it passed these
gates, not that nothing is wrong.

> **About the author:** I started learning programming in September 2026. What I bring is cutting problems apart and a sense for program structure; the code comes from the models and the gates, and I stop the AI when it drifts rather than reading every generated line. That is one person's experience, not evidence that anyone can do the same.

In short: **a weak map produces a well-tested but weak product; a strong map — and a human who stops the agent at the right moment — produces a strong product that stays maintainable.**

### Where Zunft Fits (80/20 Cooperative Mode)

Zunft is designed to sit **underneath** your existing AI tools and repositories, not replace your whole workflow:

- **Keep your fast 80% lane** (prototypes, UI, thin I/O shells, live ops) moving fast — lock existing codebases with **`zunft scope`** (per-worktree allow/forbid boundary, `FLAG` audit log, `BLOCK` commit rejection + desktop alert) so agents cannot silently modify neighbor files.
- **Run KP1–KP4 on the 20% load-bearing core** (pure business logic, parsers, pricing, state machines, guards) so those units stay permanently low-complexity and replaceable.
- **Add a system-level PR audit when needed** via **`zunft gate diff`** (supports `[models.gate]`, e.g. Claude in read-only `command` mode, to review cross-file `git diff` against `structure_map.md` and active `scope` rules).

---

## Benchmarks (Only Half of Zunft)

> **Important:** every benchmark below ran **with no human in the loop** — one request in, one build out. That measures the pipeline alone, which is only half of Zunft. The back-and-forth and the human stop described above — the part Zunft is built for — is not measured yet, and is the hardest part to benchmark fairly.

Same app-sized request ([`local-vault`](benchmarks/local-vault-phase1/): a Markdown notes engine in Rust + TypeScript), scored by the same language-neutral test fixtures (showing run 2 with usage logged for B/D; run 1 is also in [`benchmarks/local-vault-phase1/`](benchmarks/local-vault-phase1/)):

| | A — Zunft | A1 — Zunft, local LoRA rebuild | C — Opus + map | B — Plain Opus | D — Plain Haiku |
|---|---|---|---|---|---|
| Hard checks passed | 152 / 154 | **154 / 154** | **154 / 154** | 153 / 154 | **154 / 154** |
| Policy items | 48 / 51 | 48 / 51 | **51 / 51** | 51 / 51 | 49 / 51 |
| Lines of code (nloc) | **396** | 455 | 1,290 | 1,581 *(run 1: 2,416)* | 1,509 *(run 1: 1,510)* |
| Max cyclomatic complexity | **9** | 10 | 24 | 22 *(run 1: 28)* | 21 *(run 1: 15)* |
| Functions over CCN 10 | **0** | **0** | 7 | 8 *(run 1: 16)* | 12 *(run 1: 8)* |
| Functions over CCN 15 | **0** | **0** | 2 | 3 *(run 1: 8)* | 4 *(run 1: 0)* |
| Pipeline (Architect + Auditor + Builder) | 31 calls, ~110k tokens, $0.08 | 46 calls, $0.20 (Auditor and most Builder calls on local GPUs, $0) | — | — | — |
| Maintainer / agent session | ~360k new tokens, 29 min | ~289k new tokens, 47 min | **88k tokens, 5.2 min** | 108k tokens, 8.0 min | 140k tokens, 6.0 min |

*A1* ([`examples/local-vault-hybrid/`](examples/local-vault-hybrid/)) is a later Zunft rebuild using the author's [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA) for the Auditor and Builder (not stock Gemma), with DeepSeek for the Architect and the 3 hardest Rust functions. Its structure map was corrected after A's `<h7>` miss ("`h1`–`h6` only"), so it is a rebuild from a better map, not a same-start comparison.

**What this shows:**
- **The structure map transfers:** given *only* A's `structure_map.md`, a plain Opus agent (Group C) used fewer tokens than every other plain-agent run (88k vs. 108k–140k), wrote less code (1,290 nloc), and got a perfect score (154/154 hard, 51/51 policy).
- **The pipeline enforces the complexity ceiling:** Group A is ~1/3 of Group C's size (396 nloc, including its Rust CLI) and, with A1, the **only** groups with **0 functions over CCN 10** (Group C followed the map's layout, but nothing capped per-function complexity and its `render_markdown` hit CCN 24).
- **Honest trade-off:** pushing complexity down did not break correctness, though A's two misses came from its spec boundary (`<h7>` wasn't capped in the unit spec) and the Maintainer session still costs ~3× the pipeline's tokens. Rebuilding from the corrected map (A1) closed both misses while keeping the code small and flat. All four benchmarks, including earlier runs where Zunft lost, are in **[`benchmarks/`](benchmarks/)**.

---

## How It Works

```mermaid
flowchart LR
  M["You + your agent<br/>structure_map.md · spec.md"] --> KP1{{"KP1<br/>prep check"}}
  KP1 --> A["Architect<br/>design + test cases"] --> KP2{{"KP2<br/>design check +<br/>cold audit"}}
  KP2 --> B["Builder<br/>one function at a time,<br/>never sees the tests"] --> KP3{{"KP3<br/>run tests<br/>in sandbox"}}
  KP3 --> KP4{{"KP4<br/>assemble +<br/>Git guard"}} --> P["✅ Verified unit"]
  KP1 -.->|fail| M
  KP2 -.->|fail| M
  KP3 -.->|fail: fix upstream| A
```

Four rules do most of the work:

1. **The map is the source; unit code is disposable.** `structure_map.md` and specs are what you maintain. Generated unit code is a build artifact you can delete and rebuild. *Scope:* this holds while you are building units. Zunft builds units from a map; it is not a tool for operating a live system. Once a product has real users, data migrations, compatibility promises and production bugs are not pure functions of the map, and some changes will need to be made and reviewed by hand.
2. **Separation of powers.** Each role (Architect, Auditor, Builder) is a separate model call with a narrow context. The Auditor has no chat history. The Builder never sees the test cases it is graded on.
3. **Fail-closed gates.** A failed keypoint (KP) stops the pipeline and sends the problem back to the role that caused it — nobody downstream patches around it.
4. **Git guard & task scope.** `product_guard` blocks unverified edits to strict paths, and `zunft scope` locks per-worktree allow/forbid boundaries when adding features to existing codebases (`FLAG` audit trail on working-tree drift or unlock; `BLOCK` + desktop notice on out-of-scope commits).

Your agent acts as the **Maintainer**: it drives the `zunft` CLI and never hand-writes product code. The full pipeline is specified in [`docs/pipeline-spec.md`](docs/pipeline-spec.md).

### How Zunft differs from Spec Kit, Kiro and Tessl

[GitHub Spec Kit](https://github.github.com/spec-kit/), [Kiro](https://kiro.dev/) and [Tessl](https://tessl.io/) also put a spec before the code, and also treat code as derived from it. Zunft shares that starting point. What it adds is separation and enforcement:

- **Gates are code, not prompts.** Each keypoint is a deterministic check that stops the pipeline; the agent cannot talk its way past it.
- **The Builder is blind.** It writes one function at a time and never sees the test cases it is graded on.
- **The Auditor is cold.** A separate model call with no chat history checks the documents for contradictions before any code is written.
- **Nobody downstream patches the gap.** A failure is sent back to the role that caused it instead of being fixed in place.

These are the parts to judge Zunft on. If you already use one of the tools above, Zunft is the stricter, slower option.

---

## Quickstart (Cloud Only, No GPU)

Requires Python ≥ 3.11. The sandboxed build (KP3/KP4) needs Linux or WSL2 with `bwrap`; everything else also runs on macOS and Windows.

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft && cd zunft
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mkdir -p ~/.config/zunft ~/.local/share/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml
export DEEPSEEK_API_KEY="sk-your-key"   # or any OpenAI-compatible endpoint

zunft doctor                            # check your setup
```

<details>
<summary>Upgrading from a checkout before the package refactor (#15)</summary>

1. Re-install so the new `zunft` entry point is registered: `pip install -e ".[dev]"`.
2. Re-run `zunft init-product <repo>` once per product: it repoints each product's Git hook at the new guard (`zunft doctor` flags any hook that still points at a missing file).
3. If an MCP client runs Zunft's server by path (`tools/cli/server.py`), change it to `<your venv>/bin/python -m zunft.cli.server`.

</details>

Build your first unit:

```bash
zunft init-product ./my-app             # structure_map.md, acceptance.json, AGENTS.md, Git guard
zunft init-unit    ./my-app/units/core_unit

zunft check-prep   ./my-app/units/core_unit   # KP1
zunft architect    ./my-app/units/core_unit
zunft check-design ./my-app/units/core_unit   # KP2a
zunft audit        ./my-app/units/core_unit   # KP2b
zunft build-unit   ./my-app/units/core_unit   # KP3
zunft build        ./my-app/units/core_unit   # KP4

zunft cost ./my-app                     # token + USD totals from usage.jsonl
```

In practice you give your agent the [`structure-map`](skills/structure-map/SKILL.md) skill and let it run these commands. Your job is the part above: argue about the map, watch the signals, and stop the agent when it drifts. Use `zunft board` to keep an eye on every unit while it runs.

---

## Examples

Every function in each `core/` was written by the blind Builder with zero hand edits, and each example ships its map, specs, test cases and audit reports.

| Example | Languages | Modeled on |
|---|---|---|
| [`mini-just`](examples/mini-just/) — task runner planner | Rust + Python + TS | casey/just |
| [`local-vault`](examples/local-vault/) — Markdown notes engine | Rust + TS | Obsidian-style vaults |
| [`focus-log`](examples/focus-log/) — focus timer & worklog (local models) | Python | Timewarrior |
| [`bill-split`](examples/bill-split/) — group expense splitter | TS | Splitwise / Spliit |
| [`env-lint`](examples/env-lint/) — `.env` linter | Go | dotenv-linter |
| [`semver-check`](examples/semver-check/) — caret range matcher | Rust | dtolnay/semver |

`sub-ledger`, `log-pulse` and `mini-tokei` are benchmark subjects; see [`benchmarks/`](benchmarks/). Supported unit languages: Python, TypeScript, Go, Rust and C.

---

## Models and Cost

Each pipeline role is a slot in `zunft.toml`. Any slot can use:

- **an OpenAI-compatible API** (DeepSeek, OpenRouter, OpenAI, …),
- **a subscription CLI** (`mode = "command"`, e.g. `claude -p`) run in an empty temp dir, or
- **a local `llama-server`**, e.g. the companion [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA) (Apache 2.0).

> **Local results depend on the CPT-LoRA training.** Every local-model run in this repo (for example [`local-vault-hybrid`](examples/local-vault-hybrid/) and [`focus-log`](examples/focus-log/)) uses these continued-pretraining adapters, not stock Gemma 4. In the author's runs, the untrained base models behaved differently in Zunft's roles: they got caught in thinking loops and did not follow the role formats reliably. Expect different results if you plug in an untrained local model.

Pipeline cost (Architect + Auditor + Builder) is typically **a few cents per unit**; `zunft cost` reports the exact figure from committed `usage.jsonl` files. **Most of the real cost is your Maintainer agent session**, which Zunft does not run or bill (in the `local-vault` benchmark it used about 3× the pipeline's tokens). Model recommendations, the author's own setup and training notes are in [`docs/models.md`](docs/models.md) and [`docs/lora-data-concept.md`](docs/lora-data-concept.md).

---

## More Tools

- **`zunft rules`** — declare per-path strictness (`strict`, `guarded`, `shell`, `sandbox`) without Zunft imposing an architecture. Templates: [`templates/structure-map/`](templates/structure-map/).
- **`zunft board`** — zero-dependency web dashboard for products, units and pipeline status. `--lan` exposes it to your phone (token auth on by default). Its core was itself built with Zunft.
- **`zunft lang en | zh-TW`** — switch CLI and board language.

---

## Status and Known Gaps

Zunft is at **v0.1**. Being honest about where it stands:

- Benchmarks so far have no human in the loop and test one-shot builds (A has 1 run; B and D have 2; C has 1). Zunft does not yet stop on its own when the Maintainer drifts; it relies on you to. The main claim — that rebuilding from the map keeps a product maintainable over many changes — needs phase-2 (change request) benchmarks, which are not done yet.
- **The harness itself needs the same discipline as the code it guards.** The package refactor is done ([#15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)): the harness is now a standard `zunft` Python package with English identifiers and a normal `zunft` entry point (data formats such as `結構圖.md` and JSON keys are unchanged). `precheck_all` was rebuilt through Zunft's own pipeline (59 → 4, see [the case study](docs/case-studies/two-maintainers.md)), but the harness as a whole does **not** yet pass its own complexity gate: 40 functions are over CC 10 (ruff C901), and nothing yet stops new ones ([#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30)).

Issues and benchmark reproductions are welcome.

## Tests

```bash
pytest -q tests/
```

## License

**Can I just `pip install` it?** Yes, if you are an individual, a noncommercial organization, or a business with fewer than 100 people and under US$1M revenue. Larger companies need a commercial license first.

- **Zunft**: free for individuals, small businesses (< 100 people and < US$1M revenue) and noncommercial use, including commercial products, under [PolyForm Small Business 1.0.0](LICENSE). Larger companies: **USD $299 one-time company-wide buyout** (covers all `v0.x` and `v1.x` releases) — see [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
- **Your code is yours.** The license covers Zunft, not what you build with it.
- **LoRA adapters (v1)**: Apache 2.0.

*Zunft* is German for "craft guild" — from Old High German *zumft*: order, discipline, a proper standard.
