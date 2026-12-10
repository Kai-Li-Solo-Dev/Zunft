"""Compatibility shim (#15): the CLI / MCP server moved to zunft/cli/server.py.

An MCP client configured to run `python3 tools/cli/server.py` by path keeps working:
running this file starts the real server, and importing it re-exports it.
"""
import runpy
import sys
from pathlib import Path

# source checkout: tools/cli/ -> repo root; installed wheel: zunft_runtime/cli/ -> site-packages
_ROOT = Path(__file__).resolve().parents[2]
if (_ROOT / "zunft" / "__init__.py").exists() and str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

if __name__ == "__main__":
    runpy.run_module("zunft.cli.server", run_name="__main__", alter_sys=True)
else:
    from zunft.cli.server import *  # noqa: F401,F403
