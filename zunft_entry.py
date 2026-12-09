"""Thin console-script entrypoint for `pip install .` and `pip install -e .` (`zunft` CLI)."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    root = Path(__file__).resolve().parent
    candidates = (
        root / "tools" / "cli" / "bin" / "zunft",
        root / "tools" / "出口" / "bin" / "zunft",
        root / "zunft_runtime" / "cli" / "bin" / "zunft",
    )
    for cand in candidates:
        if cand.exists():
            sys.argv[0] = "zunft"
            runpy.run_path(str(cand), run_name="__main__")
            return
    raise SystemExit("error: could not locate Zunft CLI script under tools/cli/bin/zunft or zunft_runtime/cli/bin/zunft")


if __name__ == "__main__":
    main()
