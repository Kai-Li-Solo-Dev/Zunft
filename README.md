# Zunft

[![Zunft CI](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml/badge.svg)](https://github.com/Kai-Li-Solo-Dev/Zunft/actions/workflows/ci.yml)

> **English** | [繁體中文](README.zh-TW.md)

> **Zunft** *(German: craft guild; Old High German `zumft` — discipline, order, proper standard)*
> A **disciplined, fail-closed AI engineering harness** for building maintainable software.

Most AI coding tools optimize for speed and vibe-coding demos. **Zunft is intentionally the opposite**: slow, high-thinking, human-in-the-loop at architectural boundaries, and strictly fail-closed at every keypoint so your codebase stays maintainable months later.

Zunft sits **underneath** whatever AI coding agent you already use (Claude Code, Antigravity, Cursor, Codex, OpenCode). It enforces deterministic gates (`KP1 -> KP4`), separation of powers between roles, and config-driven Git guards (`product_guard`) — without forcing a single software architecture on your project.

**Zunft does not replace engineering judgment — it locks it in so the AI cannot route around it.**

---

## Real Examples (All-Cloud vs. Hybrid Local)

Real everyday apps built end-to-end with Zunft — including peer-referenced `structure_map.md`, `design.md`, `cases_*.json`, and real `KP2b` audit reports. Full breakdown in **[`examples/`](examples/README.md)**:

| Example App | Peer Reference | Mode | Verified Core (Zero Hand-Edits) | Pipeline API Cost* |
|---|---|---|---|---|
| **[`examples/focus-log/`](examples/focus-log/)** — Developer Focus Timer & Worklog (Python + local web UI) | Timewarrior | **Hybrid Local** | 5/5 functions (`core/timeline_core.py`) | **\$0.0041** (local 12B/4B LoRA \$0) |
| **[`examples/bill-split/`](examples/bill-split/)** — Group Expense Splitter (TypeScript, Node.js native `.ts`) | Splitwise / Spliit | **All-Cloud (0 GPU)** | 3/3 functions (`core/split_core.ts`) | **~\$0.006** |
| **[`examples/env-lint/`](examples/env-lint/)** — `.env` Duplicate & Diff Linter (Go) | dotenv-linter | **All-Cloud (0 GPU)** | 3/3 functions (`core/env_core.go`) | **~\$0.006** |
| **[`examples/semver-check/`](examples/semver-check/)** — SemVer Caret Range Matcher (Rust) | dtolnay/semver | **All-Cloud (0 GPU)** | 3/3 functions (`core/semver_core.rs`) | **~\$0.006** |

*\*Pipeline API cost covers Zunft's bottom-layer `KP1 -> KP4` slots (Architect / Auditor / Builder). It excludes your Lead/Maintainer agent session (e.g., Gemini, Claude Code, or Codex), which typically uses an estimated **~20k–50k total tokens (~15–25 tool turns)** for a clean 3–5 function unit — with zero tokens spent hand-writing core unit code.*

**Benchmark subjects**: `sub-ledger`, `log-pulse` and `mini-tokei` also live under `examples/`, but they are used as subjects of head-to-head comparisons against plain AI agents rather than as showcase examples. Results, including where Zunft lost, are in **[`benchmarks/`](benchmarks/)** (`mini-tokei` in progress).

---

## Why Zunft Exists: First Principles

Most of the industry is betting that bigger models, longer context windows, and more compute will eventually deliver *zero hallucination, infinite context, and zero decay*. **Zunft starts from a more conservative engineering premise — that relying on model scaling alone fights the mechanics of current systems:**

1. **Post-industrial data shows finished artifacts, not thinking loops.** Almost all public corpora (papers, textbooks, merged code) erase the hesitation, dead ends, and macro-micro recalibration that produced them. Models learn what perfection *looks like*, not the critical-thinking process required to reach it.
2. **Static weights conflate storage with reasoning.** Current Transformers pack massive static knowledge into fixed weights, and attention dilutes as context grows. Asking one prompt window to hold both your entire codebase and sharp local judgment degrades both.
3. **Zunft builds the missing half *outside* the model.** Instead of asking an LLM to hold your entire codebase without decaying:
   - **External deterministic memory & gates**: Project state, contracts, and change boundaries live in Git, `structure_map.md`, `product_guard`, and `KP1 -> KP4`.
   - **Pure thinking-loop executors**: Each model slot receives a razor-narrow context window so even small models (like a 4B Code Builder or 12B Cold Auditor trained on classical reasoning loops) rival frontier cloud models on disciplined tasks.

Read **[`docs/lora-data-concept.md`](docs/lora-data-concept.md)** for the full training methodology, failure case studies, and CPT Practitioner Q&A.

---

## What Zunft Does — and Doesn't — Do

Zunft is a tool. The quality of what you build still depends on the person deciding how the product is split, what each unit must do, and which trade-offs are acceptable. Zunft cannot make those calls for you.

What it does is change how your judgment reaches the code:

- **Raises the floor**: `product_guard` blocks unverified changes, the Builder never sees the tests it is graded on, and a cold Auditor checks your documents for contradictions before any code is written. Even with average experience, it is hard to end up with a tangled codebase.
- **Amplifies the ceiling**: Experienced engineers write their judgment into `structure_map.md`, specs, and `zunft rules`. Zunft then makes every AI slot follow it, every time, without drifting.

In short: a weak `structure_map.md` produces a well-tested but weak product. A strong one produces a strong product that stays maintainable.

---

## How Zunft Is Meant to Be Used: The Map Is the Source, Code Is Disposable

Building a product is not one pass from idea to code. It is a long stretch of prototypes in between, and that stretch is where AI-assisted projects go wrong: the AI aims for something "perfect", misreads what you meant along the way, and stacks layer on layer. The hardest part is not fixing the drift — it is **noticing** it.

Zunft is built for that in-between stretch, with a thinking human in the loop:

1. **See the whole map first.** The Maintainer runs the `structure-map` skill: it studies real reference products, maps the current structure, and lays both side by side.
2. **Question the map.** You push back: *"Why do different references structure this so differently? Which parts actually fit what I need?"* The Maintainer compares them and proposes a better overall structure.
3. **Let the keypoints surface problems.** When something drifts, it shows up in a KP gate, an audit report, or the end result — instead of hiding in a growing codebase until you go digging.
4. **Throw the code away and rebuild.** When the structure is wrong, fix `structure_map.md` and the specs, delete the generated code, and rebuild from scratch. Because every unit is rebuilt from the map and specs, a rebuild is cheap and repeatable, and the product usually comes out better.

In Zunft, **`structure_map.md` and the specs are the real source; generated code is a disposable build artifact.** Zunft is a tool for a thinking human, not an autopilot.

> **Why this exists *(author's experience)*:** The first version of this harness was itself built with commercial AI assistants and no harness. It grew so complicated that its basic functions failed, and I could no longer steer it — the AI kept missing the point, and I often could not even tell that it had. Zunft was rewritten from scratch around keypoints and the structure map. Rebuilding only works when you can state exactly what you want, and the structure map is where that statement lives.

The [`benchmarks/`](benchmarks/) so far measure one-shot builds without a human in the loop, so they test only part of this workflow. The rebuild loop above is the main point, and it is the hardest part to benchmark fairly.

---

## Core Architecture: Separation of Powers

Each role hands off through a deterministic keypoint. A failed keypoint stops the pipeline and sends the work back upstream (dotted arrows) instead of letting the next role patch around it.

```mermaid
flowchart TD
  H["👤 Human (Owner)<br/>product direction · final acceptance"]
  M["Maintainer<br/>structure-map · spec.md"]
  KP1{{"KP1 · check-prep<br/>structure map · spec · acceptance"}}
  A["Architect<br/>design.md + cases_*.json"]
  KP2a{{"KP2a · check-design<br/>requirement coverage · function lock"}}
  KP2b{{"KP2b · audit<br/>cold Auditor, no chat history"}}
  B["Builder<br/>one function at a time<br/>blind to cases_*.json"]
  KP3{{"KP3 · run cases in sandbox<br/>fail-stop on first failure"}}
  KP4{{"KP4 · build + product_guard<br/>assemble · manifest · Git hook"}}
  P["✅ Verified product"]

  H --> M --> KP1 -->|pass| A --> KP2a -->|pass| KP2b -->|PASS| B --> KP3 -->|all pass| KP4 -->|pass| P
  KP1 -.->|block| M
  KP2a -.->|block| A
  KP2b -.->|FLAG| M
  KP3 -.->|stop · root cause upstream| A
  KP4 -.->|block| M
```

| Role | Responsibility | Default Model Slot |
|---|---|---|
| **Human (Owner)** | Product direction, Level-5 decisions, final acceptance | You |
| **Lead / Maintainer** | Orchestrates workflow via `zunft` CLI; never hand-writes product units | Your commercial AI agent |
| **Architect** | Turns plain-language specs into `design.md`, function cards & test cases | `[models.architect]` |
| **Auditor (KP2b)** | Cold, read-only cross-document audit (no chat history) before coding | `[models.auditor]` |
| **Builder (KP3)** | **Zero tool-use loop, blind to tests (`cases_*.json`), fail-stop on first failure** — implements one function card at a time and routes root cause upstream | `[models.builder]` |
| **Scout / Gate** | Scans code hotspots, compresses handoff cards, filters huge failure logs | `[models.scout]` |

Every model slot supports **standard OpenAI-compatible HTTP** *or* **Subscription CLI Mode (`mode = "command"`)**:
- **Standard Mode (Full Cloud, 0 GPU)**: Point all 4 slots at any OpenAI-compatible API (DeepSeek, OpenRouter, OpenAI, Anthropic proxy, etc.). Bottom-layer pipeline cost is typically **~\$0.04–\$0.07 per unit**.
- **Subscription CLI Mode (0 API Key)**: Set `mode = "command"` with `command = ["claude", "-p", "--tools", ""]` (or Codex / Gemini CLI non-interactive flags; see `zunft.toml.example`). Zunft pipes prompts via `stdin`, runs every call inside a fresh empty temp directory (`shell=False`) so Builder stays blind to `cases_*.json`, and reads `stdout`. *(Note: check your CLI subscription's terms of service and rate limits before automated use.)*
- **Hybrid Local Mode (Optional)**: Swap `auditor` (e.g., local **Gemma 4 12B CPT-LoRA**) and `builder` (e.g., local **Gemma 4 E4B CPT-LoRA**) to local `llama-server` endpoints for \$0 marginal execution and full offline independence.

### Author's Daily-Driver PC Setup (What I Actually Run)

Zunft doesn't require an enterprise GPU rig. My own daily hybrid setup runs on a modest consumer Linux desktop:

- **Hardware**: **AMD Ryzen 5 3500X** (6-core), **32 GB RAM**, **NVIDIA RTX 3060 (12 GB VRAM)** + **RTX 2060 (6 GB VRAM)** (18 GB total VRAM across two older cards), **Linux (Omarchy / Arch-based)**.

| Role | What I Run Daily | Where It Runs | Marginal Cost |
|---|---|---|---|
| **Lead / Maintainer** | **Gemini 4 Neon** (Antigravity CLI) | Cloud subscription | Subscription |
| **Architect (KP2a)** | **DeepSeek V4.1 1017** (`deepseek/deepseek-v4.1-flash-1017`) | Cloud API (OpenRouter) | ~\$0.004–\$0.01 / unit |
| **Cold Auditor (KP2b)** | **Gemma 4 12B CPT-LoRA** (`Q4_K_M`) | Local **RTX 3060 (12 GB)** via `llama-server` (on-demand + 5m idle unload) | **\$0** |
| **Code Builder (KP3)** | **Gemma 4 E4B CPT-LoRA** (`Q4_K_M`) | Local **RTX 2060 (6 GB)** via `llama-server` | **\$0** |
| **Builder Fallback** | **DeepSeek V4.1 1017** (`deepseek/deepseek-v4.1-flash-1017`) | Cloud API (used when a harder unit needs fallback or in all-cloud benchmarks) | Pennies / run |
| **Scout / Gate** | Local **Gemma 4 12B** (or DeepSeek) | Local RTX 3060 / Cloud | **\$0** |

*(Note: All-cloud examples and benchmarks like `bill-split`, `env-lint`, `semver-check`, and `local-vault` intentionally disable the local GPUs so anyone with 0 GPU can reproduce them with an API key alone.)*

### Recommended Model Presets by Role (Where to Spend vs. Where Not To)

| Role | Recommended Preset | Why (and what *not* to waste budget on) |
|---|---|---|
| **Lead / Maintainer** | Frontier long-context model (e.g. **Gemini**, Claude, GPT) | **Why**: Strong long-context comprehension, low confabulation/delusion, and predictable overconfidence that humans can spot quickly — ideal for `structure-map` reviews & CLI orchestration while **never burning tokens hand-writing unit code** |
| **Architect** | High-value reasoning API (e.g. **DeepSeek**) | Needs clean decomposition & JSON test-case design, not massive chat history |
| **Auditor (KP2b)** | Local **Gemma 4 12B CPT-LoRA** (or separate cloud model) | Must be **cold & independent** (zero chat history); no need for a flagship model |
| **Builder (KP3)** | Local **Gemma 4 E4B CPT-LoRA** (or DeepSeek fallback) | Narrow single-function blind execution; **never needs a flagship model** |
| **Scout / Gate** | Local 12B or cheap fast cloud model | Mechanical AST compression & failure-log filtering; keeps Maintainer context lean |

> **Personal field notes on choosing a Maintainer model *(author's experience, YMMV)***:
> For the Maintainer role, benchmark scores matter less than **how easily a human can spot the model's failure mode**:
> - **Gemini** *(my default)*: Strong long-context comprehension, low confabulation, and when it gets overconfident, it tends to be transparent enough for a human to catch and correct quickly.
> - **Claude**: Very capable and articulate, though its strong built-in sense of "what is right" can occasionally steer a design subtly away from the user's original intent in a way that sounds so reasonable it's harder to notice early.
> - **GPT**: Powerful in general workflows, but in my experience with strict role-separated harnesses it was more prone to assuming "this is enough," crossing role boundaries, or not surfacing silent failures clearly.
>
> All slots remain fully model-agnostic — pick whichever model's failure modes you personally read best.

---

## 5-Minute Full Cloud Quickstart (0 GPU)

> **Platform Support**: The full `KP1 -> KP4` sandboxed build pipeline uses Linux `bwrap` (bubblewrap) and `bash`, so it runs natively on **Linux** and **Windows WSL2** (**Python, TypeScript, Go, Rust, and C** units supported). `zunft board`, `doctor`, `rules`, and `KP1/KP2` checks also run natively on **Linux / macOS / Windows** (verified via GitHub Actions CI).

### 1. Install & Configure

```bash
git clone https://github.com/Kai-Li-Solo-Dev/Zunft.git zunft
cd zunft
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Copy config template and set your API key
mkdir -p ~/.config/zunft
cp zunft.toml.example ~/.config/zunft/zunft.toml
export DEEPSEEK_API_KEY="sk-your-key"
mkdir -p ~/.local/share/zunft
```

### 2. Verify Your Environment

```bash
zunft doctor
```

Switch CLI & Board language anytime (`en` is the default on non-Chinese systems):

```bash
zunft lang          # list languages
zunft lang en       # English
zunft lang zh-TW    # 繁體中文
```

### 3. Scaffold & Run Your First Unit

```bash
# Create a product repo with structure_map.md, acceptance.json, AGENTS.md, and product_guard Git hook
zunft init-product ./my-app

# Create a unit ready to pass KP1 immediately
zunft init-unit ./my-app/units/core_unit

# Walk the fail-closed pipeline (KP1 -> KP4)
zunft check-prep   ./my-app/units/core_unit
zunft architect    ./my-app/units/core_unit
zunft check-design ./my-app/units/core_unit
zunft audit        ./my-app/units/core_unit
zunft build-unit   ./my-app/units/core_unit
zunft build        ./my-app/units/core_unit
```

---

## Config-Driven Discipline Layers (`zunft rules`)

Zunft does **not** dictate whether you write MVC, Clean Architecture, a CLI, a game, or embedded firmware. Instead, you declare **change strictness** per path in your project's `zunft.toml`:

```toml
[guard]
strict = ["core/*.py"]      # 0-tolerance: every change requires verification
guarded_limit = 3           # Unverified edits allowed before [BLOCK] (factory default: 3)
shell = ["cli.py"]          # Thin I/O shell paths
sandbox = ["scratch/*"]     # Free-play prototypes (zunft.toml itself is never ignored)
```

Manage rules via CLI and reset to factory defaults anytime:

```bash
zunft rules ./my-app
zunft rules set strict "core/*.py" ./my-app
zunft rules set guarded_limit 2 ./my-app
zunft rules reset ./my-app   # 1-command factory reset
```

Swap domain architecture templates from [`templates/structure-map/`](templates/structure-map/) (`cli-tool.md`, `core-and-shell.md`, or contribute your own).

---

## Cross-Platform Board & Phone Web App (`zunft board`)

> **Dogfooded with Zunft**: Zunft Board's core (`harness_status`) was itself built end-to-end through Zunft in ~1 hour — **\$0.0645 total DeepSeek API cost** (7/7 functions passed on the local 4B Builder at \$0 marginal cost).

Monitor all products, units, 6-stage pipelines, error ownership (`ENV` / `MAINTAINER` / `ARCHITECT` / `GUARD`), and design docs from one zero-dependency web board (Linux / macOS / Windows):

```bash
# Local desktop only (127.0.0.1:8765)
zunft board

# Open to your phone on LAN or Tailscale
zunft board --lan --port 8765
```

**3-Step Phone Access (PWA)**:
1. Start `zunft board --lan --port 8765` on your dev machine.
2. Open `http://<LAN-IP-or-Tailscale-IP>:8765` in Safari / Chrome on your phone.
3. Tap **Share → Add to Home Screen** to pin Zunft Board like a native app.

---

## Companion LoRA Weights & Training Philosophy

- **Download adapters (GGUF LoRA only)**: **[`Kai-li-dev/Zunft-Gemma4-CPT-LoRA`](https://huggingface.co/Kai-li-dev/Zunft-Gemma4-CPT-LoRA)** on Hugging Face (`gemma4-e4b-cpt-lora-level1.gguf` for Code Builder, `gemma4-12b-cpt-lora-level12.gguf` for Cold Auditor).

Zunft's local models (**Gemma 4 E4B CPT-LoRA** for Code Builder and **Gemma 4 12B CPT-LoRA** for Cold Auditor) are trained with a very different philosophy from generic coding benchmarks — including a full negative case study on why forcing an incompatible base model fails. Read **[`docs/lora-data-concept.md`](docs/lora-data-concept.md)** before training or forking your own adapters.

---

## Running Tests & Public Stability Checks

```bash
mkdir -p /tmp/zunft_test_data
ZUNFT_DATA_DIR=/tmp/zunft_test_data pytest -q tools/
ruff check --select F841,SIM115 tools/judge1 tools/cli tools/product_guard
bandit -r -lll tools/judge1 tools/cli tools/product_guard tools/scout_bench
```

---

## License

- **Individual developers, freelancers, small businesses & noncommercial organizations**: **Free — including for commercial products** — under the [PolyForm Small Business License 1.0.0](LICENSE). "Small business" means fewer than 100 people (employees + contractors) **and** under USD 1M revenue (2019 dollars, inflation-adjusted) in the prior tax year.
- **Larger companies**: Affordable commercial licensing is available — see [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
- **Your code is yours**: Code and other output you produce with Zunft belongs to you. Zunft's license covers Zunft itself, not the software you build with it.
- **Companion LoRA weights (v1)**: [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) — free for everyone, including commercial use (built on Gemma 4, which is also [Apache 2.0](https://ai.google.dev/gemma/apache_2)). Future adapter versions will state their own license.

> **v0.2 Roadmap Note**: All user-facing surfaces (CLI, Zunft Board, Skills, templates, docs, and project files) are English-first with full `zh-TW` support. A few legacy internal Python modules/comments under `tools/judge1/` retain their original Taiwanese working names and are scheduled for progressive refactoring in `v0.2`.
