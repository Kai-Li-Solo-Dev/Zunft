# Quickstart

> **English** | [繁體中文](quickstart.zh-TW.md)

## Quickstart (Cloud Only, No GPU)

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

In practice you give your agent the [`structure-map`](../skills/structure-map/SKILL.md) skill and let it run these commands. Your job is the part above: argue about the map, watch the signals, and stop the agent when it drifts. Use `zunft board` to keep an eye on every unit while it runs.

## Tests

```bash
pytest -q tests/
```
