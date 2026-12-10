"""Compatibility shim (#15): product_guard moved to zunft/guard/guard.py.

Git hooks installed by earlier versions of `zunft init-product` call this file by absolute
path, so it forwards to the new location instead of failing (a failing reference-transaction
hook would block Git in those products). New hooks point at zunft/guard/guard.py directly.
"""
import runpy
import sys
from pathlib import Path

# source checkout: tools/product_guard/ -> repo root; installed wheel: zunft_runtime/product_guard/ -> site-packages
_NEW = Path(__file__).resolve().parents[2] / "zunft" / "guard" / "guard.py"
sys.argv[0] = str(_NEW)
runpy.run_path(str(_NEW), run_name="__main__")
