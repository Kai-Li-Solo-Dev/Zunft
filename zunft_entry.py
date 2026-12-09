"""Thin console-script entrypoint for `pip install -e .` (`zunft` CLI)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    for sub in ("cli", "出口"):
        cand = root / "tools" / sub / "bin" / "zunft"
        if cand.exists():
            sys.argv[0] = "zunft"
            runpy.run_path(str(cand), run_name="__main__")
            return
    raise SystemExit("error: could not locate Zunft CLI script under tools/cli/bin/zunft")


if __name__ == "__main__":
    main()
