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

| Product | What it is | Size | Links |
|---|---|---|---|
| **Zunftlink** | Zero-LLM Spec ↔ Code drift checker (Apache-2.0) | 10 units · 129 functions · 1,737 tests | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **Zunenv** | Zero-LLM env & deployment config auditor (Apache-2.0) | 9 units · 166 functions · 1,549 tests | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunenv) |

- **The person cuts, the gates hold.** Rebuilding its own most complex function (`precheck_all`, CC 59), the AI Maintainer first tried to split it and lock in the old behaviour. The human stopped it and asked what it was really for: "language knowledge does not belong in the harness". The gates then held that cut — the cold audit caught three spec problems, one an old bug — and it came out at CC 4. [Full record](docs/case-studies/two-maintainers.md)
- **The pipeline alone keeps code small.** On an app-sized benchmark with no human in the loop: 152–154 of 154 checks (plain agents: 153–154) with a quarter to a third of the code, at roughly 3× the tokens and 4× the time. [Tables, including losses](benchmarks/)
- **Not shown yet:** that others get the same results, that it beats working by hand, or that rebuilding keeps a product maintainable over many changes.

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

Zunft is not an autopilot. It assumes the person in the loop brings:

- **Structural critical thinking** — asking what a problem really is, not treating the symptom.
- **Programming sense** — knowing what grows, where boundaries are, what should not mix. Not necessarily writing code.

With both, Zunft turns your judgment into gates every AI step must pass. Without them, it builds a wrong map very neatly: every test green, cut in the wrong place. A green run means it passed these gates, not that nothing is wrong.

**It costs more up front** than asking a model directly. The bet — not yet measured — is that code built and rebuilt through Zunft stays small enough for a person to manage.

> **About the author:** I started learning programming in September 2026. I bring problem-cutting and a sense for structure; the code comes from the models and the gates, and I stop the AI when it drifts. One person's experience, not evidence anyone can do the same.

---

## Status and Known Gaps

Zunft is at **v0.1**.

- **Benchmarks are thin:** one-shot builds, no human in the loop, 1–2 runs each. The main claim needs change-request benchmarks that are not done yet.
- **Zunft does not stop drift on its own;** it relies on you.
- **The harness has not passed its own gate:** 41 functions in `zunft/` are still over CC 10. A CI ratchet ([#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30)) keeps it from getting worse.

Issues and benchmark reproductions are welcome.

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
