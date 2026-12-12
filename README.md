# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> **English** | [繁體中文](README.zh-TW.md)

**Zunft is a harness for human–AI collaboration, not for automation. It keeps an AI coding agent from quietly drifting away from what you meant, and makes the drift visible early enough for you to stop it.**

**You maintain the map; the AI rebuilds the code.** You and your AI agent agree on a `structure_map.md` and short specs. Zunft walks every unit through four fail-closed gates. When the structure is wrong, you fix the map, throw the code away, and rebuild.

Works with Claude Code, Cursor, Codex, Antigravity, OpenCode or any agent that can run a CLI; cloud models or [small local LoRA models](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA).
**License:** source-available, not open source; free for individuals and companies under 100 people and US$1M revenue. [Details](#license)

**Docs:** [Quickstart](docs/quickstart.md) · [Using Zunft](docs/using-zunft.md) · [Pipeline spec](docs/pipeline-spec.md) · [Models](docs/models.md) · [Benchmarks](benchmarks/) · [Case studies](docs/case-studies/two-maintainers.md) · [Comparison](docs/comparison.md) · [All docs](#documentation)

![One unit from KP1 to KP4, with one gate block (real run, waiting sped up)](docs/demo/zunft-demo.gif)

---

## What it has produced

| Product | What it is | Size & pipeline API | Links |
|---|---|---|---|
| **Zunftlink** (`v0.2.2`) | Zero-LLM Spec ↔ Code drift checker (Rust, Apache-2.0) | 7 units · 105 functions · ~3.4k LOC · 4 Cargo deps · ~$2.51 | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **Zunenv** (`v0.2.2`) | Zero-LLM, fail-closed env & deployment config auditor (Python, Apache-2.0) | 9 units · 327 functions · ~4.2k LOC · 0 runtime deps · 1,572 cases · ~$3.83 | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunenv) · [PyPI](https://pypi.org/project/zunenv/) |

- **Two standalone tools, built and iterated through the same harness.** Both shipped in 1–2 overlapping days (~$6.35 combined pipeline API + ~$19 Maintainer quota — ~40% Google $100/mo + ~20% Claude $200/mo weekly — ≈ ~$25 total AI spend, excluding human time). Zunftlink was rebuilt from Python v0.1.0 into a single Rust binary for v0.2.0; when outside testing caught 4 false-clean gaps in Zunenv, fixing all four and wiring all 1,572 unit cases into `pytest` added ~39 net lines to core code and 0 dependencies. Cost spikes and friction found along the way fed directly back into Zunft.
- **The person cuts, the gates hold.** Rebuilding its own hardest function (`precheck_all`, CC 59), the AI Maintainer first tried to split it and lock in the old behaviour. The human stopped it ("language knowledge does not belong in the harness"); the gates held that cut — cold audit caught three spec problems, one an old bug — and it came out at CC 4. [Full record](docs/case-studies/two-maintainers.md)
- **The pipeline alone keeps code small.** Unattended app-sized benchmark: 152–154 of 154 checks (plain agents: 153–154) in a quarter to a third of the code, at ~3× tokens and ~4× time. [Tables, including losses](benchmarks/)
- **Role fit beats model strength.** With Claude on every role (a TypeScript game for young children, stopped after 2 of 6 units), the checking roles caught real design gaps, while the producing roles (Maintainer, Architect) over-specified and took about 12 rounds for 4 units. [Details](docs/models.md#also-tested-claude-on-every-role-a-typescript-game-2026-12-12)
- **Not shown yet:** 100k+ LOC codebases, that others get the same results, that it beats working by hand, or long-term maintainability over many changes.

---

## How It Works

The problem is not "AI writes wrong code" but **expansion**: an agent misreads intent a little at a time and stacks layer on layer until nobody can steer it. Zunft cannot notice that for you; it makes the drift **show up** so you can stop it.

| Role | What they do |
|---|---|
| **You** | Decide what the product is, question the map, **press stop**. |
| **Maintainer** (your AI agent) | Drafts the map and specs, drives the `zunft` CLI. Never hand-writes product code. |
| **Pipeline** (Architect → Auditor → Builder) | Builds the agreed map unit by unit; fails loudly when something doesn't fit. |

<p align="center"><img src="docs/images/pipeline.en.png" width="400" alt="Zunft pipeline: you and your agent write structure_map.md and spec.md; KP1 prep check; Architect writes design and test cases; KP2 design check and cold audit; Builder writes one function at a time without seeing the tests; KP3 runs tests in a sandbox; KP4 assembles with a Git guard; result is a verified unit. An optional Overall Auditor runs zunft gate map before KP1 and zunft gate diff before the pull request; only major problems (BLOCK or FAIL) stop you. KP1 and KP2 failures go back to you; KP3 failures go back to the Architect."></p>

<!-- Source: docs/images/pipeline.en.mmd. Regenerate: npx @mermaid-js/mermaid-cli -i docs/images/pipeline.en.mmd -o docs/images/pipeline.en.png -s 2 -b white -->

1. **The map is the source; unit code is disposable.** Delete and rebuild at will — while building units. A live product with real users still needs some changes made and reviewed by hand.
2. **Separation of powers.** Each role is a separate model call. The Auditor has no chat history; the Builder never sees the tests it is graded on.
3. **Fail-closed gates.** A failed keypoint stops the pipeline and goes back to the role that caused it.
4. **Git guard & task scope.** `product_guard` blocks unverified edits; `zunft scope` locks existing code so Zunft runs only on the load-bearing core, under your existing tools.

Day-to-day use, signals to watch and the optional Overall Auditor: [`docs/using-zunft.md`](docs/using-zunft.md) · [`docs/models.md`](docs/models.md).

---

## Quickstart

Python ≥ 3.11. The sandboxed build (KP3/KP4) needs Linux or WSL2 with `bwrap`.

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft && cd zunft
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mkdir -p ~/.config/zunft ~/.local/share/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml

zunft models use claude-cli             # or codex-cli, gemini-cli, deepseek, ollama, …
zunft doctor                            # check your setup
```

First unit: [`docs/quickstart.md`](docs/quickstart.md). All presets and per-role models: [`docs/models.md`](docs/models.md).

---

## Is Zunft for you?

Zunft assumes the human in the loop brings **structural critical thinking** (asking what a problem really is, not patching symptoms) and **programming sense** (where boundaries belong, even if you don't write the code yourself). Without both, it builds a wrong map very neatly: every test green, cut in the wrong place. It costs more up front than prompting directly; the unmeasured bet is that rebuilt code stays small enough to manage.

> **About the author:** I started learning programming in September 2026. I bring problem-cutting and a sense for structure; models and gates write the code, and I stop the AI when it drifts. One person's experience, not proof anyone can do the same.

---

## Status and Known Gaps

Zunft is at **v0.1**: one-shot unattended benchmarks only (1–2 runs each; change-request benchmarks not done yet), drift still relies on you to stop it, and `zunft/` itself still has 41 functions over CC 10 under a CI ratchet ([#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30)). Issues and benchmark reproductions are welcome.

---

## Documentation

| Getting started | Going deeper | Evidence |
|---|---|---|
| [Quickstart](docs/quickstart.md) | [Pipeline spec & complexity caps](docs/pipeline-spec.md) | [Benchmarks](benchmarks/) |
| [Using Zunft day to day](docs/using-zunft.md) | [Model slots & cost](docs/models.md) | [Two maintainers (precheck_all)](docs/case-studies/two-maintainers.md) |
| [Examples](examples/) | [Source map of `zunft/`](docs/harness-map.md) | [All-cloud `bill-split` rebuild](docs/case-studies/cloud-run-bill-split.md) |
| [Comparison with Spec Kit, Kiro, Tessl](docs/comparison.md) | [Why Zunft exists](docs/origin-story.md) | [`dogfood-precheck`](examples/dogfood-precheck/CASE_STUDY.md) · [`scope_core`](units/scope_core/CASE_STUDY.md) |

---

## License

- **Zunft:** free for individuals, noncommercial use and businesses under 100 people and US$1M revenue, including for commercial products — [PolyForm Small Business 1.0.0](LICENSE). Larger companies: free 60-day evaluation, then **US$299 one-time, company-wide** (all `v0.x` and `v1.x`) — [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
- **Your code is yours.** The license covers Zunft, not what you build with it.
- **LoRA adapters (v1):** Apache 2.0.

*Zunft* is German for "craft guild" — from Old High German *zumft*: order, discipline, a proper standard.
