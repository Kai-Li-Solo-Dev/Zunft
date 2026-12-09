# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> **English** | [繁體中文](README.zh-TW.md)

**Zunft is a harness for human–AI collaboration, not for automation. It keeps an AI coding agent from quietly drifting away from what you meant, and makes the drift visible early enough for you to stop it.**

You and your AI agent (the *Maintainer*) agree on *what* the product is: a `structure_map.md` and short specs. Zunft then walks every unit through four fail-closed gates — design, cold audit, blind build, verified assembly. When the structure turns out to be wrong, you fix the map, throw the generated code away, and rebuild.

Works with Claude Code, Cursor, Codex, Antigravity, OpenCode or any agent that can run a CLI. Runs fully in the cloud (no GPU) or with small local models.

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

### Who gets what out of it

- **Senior engineers** already have the instinct to stop an agent the moment it goes off course, and they write sharper maps and specs. Zunft turns that judgment into rules every AI step must follow, every time.
- **Newer developers** may not have that instinct yet. Zunft won't stop for you automatically, but it puts the warning signs where you can see them — if you learn to read them and press stop, you can still keep a codebase maintainable.

> **About the author:** I only started learning programming in September 2026. Zunft and every example in this repo were built by someone in exactly the "newer developer" position above — not by reading the code line by line, but by arguing over the structure map, watching the signals, and stopping the AI when it drifted. If it works for me, a senior engineer should get far more out of it.

In short: **a weak map produces a well-tested but weak product; a strong map — and a human who stops the agent at the right moment — produces a strong product that stays maintainable.**

---

## Benchmarks (Only Half of Zunft)

> **Important:** every benchmark below ran **with no human in the loop** — one request in, one build out. That measures the pipeline alone, which is only half of Zunft. The back-and-forth and the human stop described above — the part Zunft is built for — is not measured yet, and is the hardest part to benchmark fairly.

Same app-sized request ([`local-vault`](benchmarks/local-vault-phase1/): a Markdown notes engine in Rust + TypeScript), scored by the same language-neutral test fixtures:

| | Zunft | Plain agent (Opus) | Plain agent (Haiku) |
|---|---|---|---|
| Hard checks passed | 152 / 154 | 153 / 154 | **154 / 154** |
| Lines of code | **290** | 2,416 | 1,510 |
| Max cyclomatic complexity | **9** | 28 | 15 |
| Functions over complexity 10 | **0** | 8 | 0 |
| Pipeline cost | $0.08 (+ Maintainer session) | not logged | not logged |

**Honest summary:** with no human involved, Zunft ties plain agents on correctness. Where it differs is size and shape — far less code, with no tangled functions. Earlier benchmarks also show where Zunft lost (missed spec contradictions, weaker self-written tests) and what was changed in response. All four benchmarks, including the losses, are in **[`benchmarks/`](benchmarks/)**.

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

1. **The map is the source; code is disposable.** `structure_map.md` and specs are what you maintain. Generated code is a build artifact you can delete and rebuild.
2. **Separation of powers.** Each role (Architect, Auditor, Builder) is a separate model call with a narrow context. The Auditor has no chat history. The Builder never sees the test cases it is graded on.
3. **Fail-closed gates.** A failed keypoint (KP) stops the pipeline and sends the problem back to the role that caused it — nobody downstream patches around it.
4. **Git guard.** `product_guard` blocks unverified edits to paths you mark as strict.

Your agent acts as the **Maintainer**: it drives the `zunft` CLI and never hand-writes product code. The full pipeline is specified in [`docs/pipeline-spec.md`](docs/pipeline-spec.md).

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

Pipeline cost (Architect + Auditor + Builder) is typically **a few cents per unit**; `zunft cost` reports the exact figure from committed `usage.jsonl` files. Your Maintainer agent session is extra. Model recommendations, the author's own setup and training notes are in [`docs/models.md`](docs/models.md) and [`docs/lora-data-concept.md`](docs/lora-data-concept.md).

---

## More Tools

- **`zunft rules`** — declare per-path strictness (`strict`, `guarded`, `shell`, `sandbox`) without Zunft imposing an architecture. Templates: [`templates/structure-map/`](templates/structure-map/).
- **`zunft board`** — zero-dependency web dashboard for products, units and pipeline status. `--lan` exposes it to your phone (token auth on by default). Its core was itself built with Zunft.
- **`zunft lang en | zh-TW`** — switch CLI and board language.

---

## Status and Known Gaps

Zunft is at **v0.1**. Being honest about where it stands:

- Benchmarks so far are one run per group, with no human in the loop, and test one-shot builds. Zunft does not yet stop on its own when the Maintainer drifts; it relies on you to. The main claim — that rebuilding from the map keeps a product maintainable over many changes — needs phase-2 (change request) benchmarks, which are not done yet.
- The `local-vault` "agent + structure map" group has not been run, so the map's effect is not yet separated from the pipeline's.
- Some internal modules under `tools/judge1/` still use Chinese working names; renaming is planned for v0.2.

Issues and benchmark reproductions are welcome.

## Tests

```bash
ZUNFT_DATA_DIR=/tmp/zunft_test_data pytest -q tools/
```

## License

- **Zunft**: free for individuals, small businesses (< 100 people and < US$1M revenue) and noncommercial use, including commercial products, under [PolyForm Small Business 1.0.0](LICENSE). Larger companies: see [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
- **Your code is yours.** The license covers Zunft, not what you build with it.
- **LoRA adapters (v1)**: Apache 2.0.

*Zunft* is German for "craft guild" — from Old High German *zumft*: order, discipline, a proper standard.
