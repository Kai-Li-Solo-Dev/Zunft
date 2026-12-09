# Zunft 4-Keypoint Pipeline Specification (`KP1 -> KP4`)

> **English** | [繁體中文](../judge1.0/做一支py.md)

Zunft enforces **only four deterministic keypoints** at role boundaries and
leaves everything between keypoints free.

## Complexity & Readability Targets

| Language | Max Cyclomatic Paths (`C901`) | Max Nesting Depth | Max Non-Empty Lines / Function |
|---|---:|---:|---:|
| **Python** | `6` | `3` | `25` |
| **Rust / C** | `10` | `3` | `40` |

## The Four Keypoints

1. **KP1 — Human ↔ Maintainer (`zunft check-prep <unit_dir>`)**
   - Verifies `structure_map.md` (4 required sections + acyclic unit DAG),
     `acceptance.json` (valid case, no unresolved `pending_decision`), `spec.md`
     (Goal, numbered Requirements, Scope & Boundaries), and `mode.txt`.
   - Blocks Architect from starting if any requirement is ambiguous or missing.

2. **KP2 — Architect → Code Builder (`zunft check-design` + `zunft audit`)**
   - **KP2a (`check-design`)**: Deterministic validation of `design.md`,
     requirement coverage, function-list lock (prevents splitting a poorly
     represented function into hacks), `cases_*.json` contract, and empty-shell
     precheck.
   - **KP2b (`audit`)**: Cold, read-only cross-document audit (`structure_map.md`
     + `spec.md` + `design.md`) with zero conversation history. Emits
     `VERDICT: PASS` or `VERDICT: FLAG`.

3. **KP3 — Blind Code Builder (`zunft build-unit <unit_dir>`)**
   - Implements **one function at a time** from its `prompt_<fn>.txt` card.
   - **Blind to `cases_*.json`**, **zero tool-use loop**, **fail-stop on first
     failure** — routes failure attribution upstream instead of hacking around
     tests.

4. **KP4 — Assembly & Product Guard (`zunft build <unit_dir>` + `product_guard`)**
   - Assembles passing functions into the final module, verifies all unit tests
     together, and writes `.build_manifest.json` hashes.
   - `product_guard` Git hook enforces config-driven `[guard]` layers
     (`strict` / `guarded_limit` / `shell` / `sandbox`) on every commit.
