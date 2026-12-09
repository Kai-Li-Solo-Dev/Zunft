"""End-to-end driver: sample.log -> Rust parse_core -> Python metrics_core -> TS view_core.

Usage: python3 e2e/run_e2e.py
Exits 0 when the final dashboard matches the expected values, 1 otherwise.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUST_DIR = ROOT / "rust" / "parse_core"
SAMPLE = Path(__file__).resolve().parent / "sample.log"

EXPECTED_INVALID_COUNT = 3  # bad level case, month 13, 4 fields (2 blank lines are not counted)
EXPECTED_SUMMARY = {
    "total_services": 3,
    "total_requests": 12,
    "critical_count": 1,
    "degraded_count": 1,
    "healthy_count": 1,
    "overall_health": "critical",
}
EXPECTED_CARD_ORDER = [
    ("payments", "critical", "25.00%"),  # 1/4 errors = 2500 bps
    ("auth", "degraded", "0.00%"),       # p95 = 450 ms
    ("api", "healthy", "0.00%"),
]


def run(cmd: list[str], stdin: str, cwd: Path = ROOT) -> str:
    result = subprocess.run(cmd, input=stdin, capture_output=True, text=True, cwd=cwd)
    if result.returncode != 0:
        sys.stderr.write(f"command failed: {' '.join(cmd)}\n{result.stderr}")
        sys.exit(1)
    return result.stdout


def main() -> int:
    run(["cargo", "build", "--offline", "--quiet"], "", cwd=RUST_DIR)
    parse_bin = RUST_DIR / "target" / "debug" / "parse_cli"

    parsed_json = run([str(parse_bin)], SAMPLE.read_text())
    metrics_json = run([sys.executable, str(ROOT / "python" / "metrics_cli.py")], parsed_json)
    view_json = run(
        ["node", "--experimental-strip-types", "--no-warnings", str(ROOT / "ts" / "view_cli.ts")],
        metrics_json,
    )

    parsed = json.loads(parsed_json)
    view = json.loads(view_json)
    cards = [(c["service"], c["health"], c["error_rate_pct"]) for c in view["cards"]]

    print("parse   :", len(parsed["entries"]), "entries,", parsed["invalid_count"], "invalid")
    print("metrics :", metrics_json.strip())
    print("summary :", json.dumps(view["summary"]))

    failures = []
    if parsed["invalid_count"] != EXPECTED_INVALID_COUNT:
        failures.append(f"invalid_count {parsed['invalid_count']} != {EXPECTED_INVALID_COUNT}")
    if view["summary"] != EXPECTED_SUMMARY:
        failures.append(f"summary {view['summary']} != {EXPECTED_SUMMARY}")
    if cards != EXPECTED_CARD_ORDER:
        failures.append(f"cards {cards} != {EXPECTED_CARD_ORDER}")

    if failures:
        print("E2E FAIL:\n  " + "\n  ".join(failures))
        return 1
    print("E2E PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
