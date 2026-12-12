# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> **English** | [繁體中文](README.zh-TW.md)

**Zunft is a harness for human–AI collaboration, not for automation. It keeps an AI coding agent from quietly drifting away from what you meant, and makes the drift visible early enough for you to stop it.**

You and your AI agent (the *Maintainer*) agree on *what* the product is: a `structure_map.md` and short specs. Zunft then walks every unit through four fail-closed gates — design, cold audit, blind build, verified assembly. When the structure turns out to be wrong, you fix the map, throw the generated code away, and rebuild.

**Four things to know first:**

- **License:** free for individuals and small companies (fewer than 100 people and under US$1M revenue), including for commercial products; larger companies can evaluate it free for 60 days, then pay US$299 once. Not open source. [Details](#license)
- **It sits under your existing tools.** Lock existing code with `zunft scope` and run KP1–KP4 only on the load-bearing core; it does not replace your whole workflow.
- **The shape is not free.** Building once costs more than asking a model directly (unattended run: Maintainer ~360k tokens, 29 min; the pipeline itself $0.08). The bet is long-term: as long as you keep maintaining or rebuilding through Zunft, the code stays at a size a person can manage, instead of growing layer on layer the way autopilot code does. That has not been measured yet.
- **The harness has not passed its own gate yet.** `zunft/` still has functions over CC 10; so far only `precheck_all` has been rebuilt, into functions of CC ≤ 6. A CI ratchet now stops the rest from getting worse.

Works with Claude Code, Cursor, Codex, Antigravity, OpenCode or any agent that can run a CLI. Runs fully in the cloud (no GPU) or with small local models fine-tuned for it — the author's own [Gemma 4 CPT-LoRA adapters](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA), not stock Gemma.

![One unit from KP1 to KP4, with one gate block (real run, waiting sped up)](docs/demo/zunft-demo.gif)

---

## ⚠️ Read This First: Zunft Is Not an Autopilot

Most harnesses try to remove the human. **Zunft is deliberately the opposite.** The problem it targets is not "AI writes wrong code" — it is **expansion**: across many prototypes, an AI agent misreads intent a little at a time, aims for something "perfect", and stacks layer on layer until nobody can steer it. The hardest part is not fixing that drift; it is *noticing* it.

Zunft cannot notice it for you. What it does is make drift **show up**, so the person in the loop can catch it:

| Role | What they do |
|---|---|
| **You (the human)** | Decide what the product is. Question the map. **Press stop** when the Maintainer starts going wrong. |
| **Maintainer (your AI agent)** | Studies reference products, drafts `structure_map.md` and specs, drives the `zunft` CLI. Never hand-writes product code. |
| **The pipeline (Architect → Auditor → Builder)** | Executes the agreed map, unit by unit, and fails loudly when something doesn't fit. |

How to work with it day to day (the back-and-forth on the map, the signals to watch, fixing upstream, where Zunft fits in an existing codebase): [`docs/using-zunft.md`](docs/using-zunft.md).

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

**Meant to be your own version, not the same for everyone.** In Zunft the human makes sure; the AI is a tool that
helps, not a replacement. Because the judgment comes from you, your Zunft should fit how you work and what you are
good at: your rules, your map, your choice of models, which gates you keep and how strict they are. Fork it and change
it to fit you, within the [license](#license).

> **About the author:** I started learning programming in September 2026. What I bring is cutting problems apart and a sense for program structure; the code comes from the models and the gates, and I stop the AI when it drifts rather than reading every generated line. That is one person's experience, not evidence that anyone can do the same.

In short: **a weak map produces a well-tested but weak product; a strong map — and a human who stops the agent at the right moment — produces a strong product that stays maintainable.**

---

## How It Works

<p align="center"><img src="docs/images/pipeline.en.png" width="400" alt="Zunft pipeline: you and your agent write structure_map.md and spec.md; KP1 prep check; Architect writes design and test cases; KP2 design check and cold audit; Builder writes one function at a time without seeing the tests; KP3 runs tests in a sandbox; KP4 assembles with a Git guard; result is a verified unit. An optional Overall Auditor runs zunft gate map before KP1 and zunft gate diff before the pull request; only major problems (BLOCK or FAIL) stop you. KP1 and KP2 failures go back to you; KP3 failures go back to the Architect."></p>

<!-- Source: docs/images/pipeline.en.mmd. Regenerate: npx @mermaid-js/mermaid-cli -i docs/images/pipeline.en.mmd -o docs/images/pipeline.en.png -s 2 -b white -->

Four rules do most of the work:

1. **The map is the source; unit code is disposable.** `structure_map.md` and specs are what you maintain. Generated unit code is a build artifact you can delete and rebuild. *Scope:* this holds while you are building units. Zunft builds units from a map; it is not a tool for operating a live system. Once a product has real users, data migrations, compatibility promises and production bugs are not pure functions of the map, and some changes will need to be made and reviewed by hand.
2. **Separation of powers.** Each role (Architect, Auditor, Builder) is a separate model call with a narrow context. The Auditor has no chat history. The Builder never sees the test cases it is graded on.
3. **Fail-closed gates.** A failed keypoint (KP) stops the pipeline and sends the problem back to the role that caused it — nobody downstream patches around it.
4. **Git guard & task scope.** `product_guard` blocks unverified edits to strict paths, and `zunft scope` locks per-worktree allow/forbid boundaries when adding features to existing codebases (`FLAG` audit trail on working-tree drift or unlock; `BLOCK` + desktop notice on out-of-scope commits).

Your agent acts as the **Maintainer**: it drives the `zunft` CLI and never hand-writes product code. Optionally, a stateless **Overall Auditor** (`[models.gate]`, e.g. read-only Claude) checks overall fit and major problems at two points: `zunft gate map` reviews `structure_map.md` before KP1 (`PASS / BLOCK`, optional non-blocking notes), and `zunft gate diff` reviews cross-file changes before a PR (`PASS / FAIL / UNSURE`). It never rewrites anything; setup in [`docs/models.md`](docs/models.md). The full pipeline is specified in [`docs/pipeline-spec.md`](docs/pipeline-spec.md).

How this differs from Spec Kit, Kiro and Tessl: [`docs/comparison.md`](docs/comparison.md).

---

## Evidence so far

**The structure is cut by the person; Zunft holds the cut.** When Zunft rebuilt its own most complex function (`precheck_all`, CC 59), the AI Maintainer's first move was to split it and lock the old behaviour in as done. The human stopped it and asked what the function was really for, until the answer changed from "this function is too long" to "language knowledge does not belong in the harness". No gate asked that question. Once the cut was made, the gates held it: the cold audit found three problems in the specs (one an old bug the old behaviour would have locked in), the simplicity gate refused versions that passed their tests but were too complex, and the core came out at CC ≤ 6 (`precheck_all` itself: 59 → 4). Full record: [`docs/case-studies/two-maintainers.md`](docs/case-studies/two-maintainers.md).

**The pipeline alone**, with no human in the loop, keeps code small: on an app-sized benchmark it scored 152–154 of 154 hard checks (plain agents: 153–154) with roughly a quarter to a third of their code and no function over CC 10, at a higher cost (its Maintainer used ~360k tokens and 29 min; the plain agents 108k–140k and 6–8 min). That measures the gates, not the part Zunft is for. Tables, including runs where Zunft lost: [`benchmarks/`](benchmarks/).

**Not shown yet:** that it helps other people working their own way (it is meant to be forked and made your own, not to give everyone the same result), that it is faster than working by hand, or that rebuilding from the map keeps a product maintainable over many changes.

---

## Built with Zunft

Standalone products built end-to-end through the Zunft pipeline:

| Product | What it is | Units / Functions / Tests | Links |
|---|---|---|---|
| **Zunftlink** | Deterministic, zero-LLM Spec ↔ Code drift checker (Apache-2.0) | 10 units · 129 functions · 1,737 tests · $0.20 HTTP API | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **Zunenv** | Deterministic, zero-LLM, boundary-aware env & deployment config auditor (Apache-2.0) | 9 units · 166 functions · 1,549 tests · $3.04 DeepSeek ZDR | [GitHub](https://github.com/Kai-Li-Solo-Dev/Zunenv) |

---

## Quickstart


Requires Python ≥ 3.11. The sandboxed build (KP3/KP4) needs Linux or WSL2 with `bwrap`; everything else also runs on macOS and Windows.

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft && cd zunft
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mkdir -p ~/.config/zunft ~/.local/share/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml

zunft models                            # which model each role uses, and the presets
zunft models use claude-cli             # pick one; no API key needed with a CLI preset
zunft doctor                            # check your setup
```

Other presets: `codex-cli`, `gemini-cli`, `deepseek`, `openai --model <name>`, `openrouter --model <name>`,
`ollama --model <name>`, `custom --url <url> --model <name>`. An API preset tells you which key to export
(e.g. `DEEPSEEK_API_KEY`). Add `--slot builder` to change one role only, or give each role its own provider
in one line: `zunft models use architect=deepseek builder=ollama:<model> auditor=gemini-cli gate=claude-cli`.

First unit, upgrade notes and tests: [`docs/quickstart.md`](docs/quickstart.md). Models and cost: [`docs/models.md`](docs/models.md). Examples: [`examples/`](examples/).

---

## Learn More

| Looking for… | Read |
|---|---|
| **Why Zunft exists** (real origin story & honest complexity disclosure) | [`docs/origin-story.md`](docs/origin-story.md) |
| **Human-in-the-loop case studies & playbook** (Claude Code vs. Antigravity side-by-side, real stops & costs) | [`docs/case-studies/two-maintainers.md`](docs/case-studies/two-maintainers.md) · [`dogfood-precheck`](examples/dogfood-precheck/CASE_STUDY.md) · [`scope_core`](units/scope_core/CASE_STUDY.md) · [all-cloud `bill-split` rebuild](docs/case-studies/cloud-run-bill-split.md) |
| **Controlled benchmarks** (including runs where Zunft lost) | [`benchmarks/`](benchmarks/) |
| **4-Keypoint spec & per-language complexity caps** | [`docs/pipeline-spec.md`](docs/pipeline-spec.md) |
| **Model slots** (Cloud API, subscription CLI `claude -p`, local LoRA, `[models.gate]`) | [`docs/models.md`](docs/models.md) |
| **Full source map of `zunft/`** | [`docs/harness-map.md`](docs/harness-map.md) |
| **Commercial license** (USD $299 one-time company-wide buyout) | [`COMMERCIAL-LICENSE.md`](COMMERCIAL-LICENSE.md) |
| **Using Zunft day to day** (signals, fixing upstream, 80/20 mode, more tools) | [`docs/using-zunft.md`](docs/using-zunft.md) |
| **Quickstart in full** (first unit, upgrading, tests) | [`docs/quickstart.md`](docs/quickstart.md) |
| **Full product built with Zunft** (10 units, 129 functions, 1,737 tests, Apache-2.0) | [`Zunftlink`](https://github.com/Kai-Li-Solo-Dev/Zunftlink) · [PyPI](https://pypi.org/project/zunftlink/) |
| **Examples** | [`examples/`](examples/) |
| **Comparison with Spec Kit, Kiro, Tessl** | [`docs/comparison.md`](docs/comparison.md) |

---

## Status and Known Gaps

Zunft is at **v0.1**. Being honest about where it stands:

- Benchmarks so far have no human in the loop and test one-shot builds (A has 1 run; B and D have 2; C has 1). Zunft does not yet stop on its own when the Maintainer drifts; it relies on you to. The main claim — that rebuilding from the map keeps a product maintainable over many changes — needs phase-2 (change request) benchmarks, which are not done yet.
- **The harness itself needs the same discipline as the code it guards.** The package refactor is done ([#15](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/15)): the harness is now a standard `zunft` Python package with English identifiers and a normal `zunft` entry point (new products get English file names such as `structure_map.md`; older products that still use the original Chinese file names keep working, and the JSON keys inside the data files are unchanged). `precheck_all` was rebuilt through Zunft's own pipeline (59 → 4, see [the case study](docs/case-studies/two-maintainers.md)), but the harness as a whole does **not** yet pass its own complexity gate: 41 functions are over CC 10 (ruff C901). Since [#30](https://github.com/Kai-Li-Solo-Dev/Zunft/issues/30), a CI ratchet keeps it from getting worse: new code must stay at CC ≤ 10, and the listed functions may only get simpler (`scripts/complexity_ratchet.py`).

Issues and benchmark reproductions are welcome.

## License

**Can I just `pip install` it?** Yes, if you are an individual, a noncommercial organization, or a business with fewer than 100 people and under US$1M revenue. Larger companies can evaluate it free for 60 days, then need a commercial license.

- **Zunft**: free for individuals, small businesses (< 100 people and < US$1M revenue) and noncommercial use, including commercial products, under [PolyForm Small Business 1.0.0](LICENSE). Larger companies: free **60-day evaluation** (see the additional permission at the top of [LICENSE](LICENSE)), then a **USD $299 one-time company-wide buyout** (covers all `v0.x` and `v1.x` releases) — see [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
- **Your code is yours.** The license covers Zunft, not what you build with it.
- **LoRA adapters (v1)**: Apache 2.0.

*Zunft* is German for "craft guild" — from Old High German *zumft*: order, discipline, a proper standard.
