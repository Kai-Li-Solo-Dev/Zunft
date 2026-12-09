"""Thin end-to-end driver for log-pulse.

Pipes e2e/sample.log through:
  Rust parse_cli (parse_core) -> JSON -> Python metrics_cli (metrics_core) -> JSON
  -> TypeScript view_cli (view_core)
and verifies the final dashboard summary. Exit code 0 on success, 1 on mismatch.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNITS = ROOT / "units"
SAMPLE = Path(__file__).resolve().parent / "sample.log"

EXPECTED_SUMMARY = {
    "total_services": 3,
    "total_requests": 15,
    "critical_count": 1,
    "degraded_count": 1,
    "healthy_count": 1,
    "overall_health": "critical",
}
EXPECTED_INVALID_COUNT = 3
EXPECTED_CARD_ORDER = [("auth", "critical", "100.00%"), ("api", "degraded", "0.00%"), ("web", "healthy", "0.00%")]
EXPECTED_SPIKES = [("api", 450, 140)]  # (service, latency_ms, p50_ms) at 2.0x P50


def run(cmd: list[str], stdin: str, cwd: Path) -> str:
    proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True, cwd=cwd)
    if proc.returncode != 0:
        sys.exit(f"step failed: {' '.join(cmd)}\n{proc.stderr}")
    return proc.stdout


def pipeline(raw_log: str) -> tuple[dict, dict]:
    rust_cmd = ["cargo", "run", "--quiet", "--offline", "--release", "--bin", "parse_cli"]
    parsed = run(rust_cmd, raw_log, UNITS / "parse_core")
    metrics = run([sys.executable, "metrics_cli.py"], parsed, UNITS / "metrics_core")
    view_cmd = ["node", "--experimental-strip-types", "--no-warnings", "view_cli.ts"]
    view = run(view_cmd, metrics, UNITS / "view_core")
    return json.loads(metrics), json.loads(view)


def check(label: str, actual: object, expected: object, failures: list[str]) -> None:
    status = "ok " if actual == expected else "FAIL"
    print(f"[{status}] {label}: {actual!r}")
    if actual != expected:
        failures.append(f"{label}: expected {expected!r}, got {actual!r}")


SEAM_LINE = "2026-04-10T12:00:00Z|ERROR|auth|503|1200\n"
SEAM_METRIC = {"service": "auth", "total": 1, "error_count": 1, "error_rate_bps": 10000, "p50_ms": 1200, "p95_ms": 1200}


def check_seam(failures: list[str]) -> None:
    """The structure map's single-line seam dry-run, end to end."""
    metrics, view = pipeline(SEAM_LINE)
    check("seam metrics", metrics["metrics"], [SEAM_METRIC], failures)
    check("seam unhealthy card pct", [c["error_rate_pct"] for c in view["unhealthy_cards"]], ["100.00%"], failures)
    check("seam overall_health", view["summary"]["overall_health"], "critical", failures)


def main() -> int:
    failures: list[str] = []
    check_seam(failures)
    metrics, view = pipeline(SAMPLE.read_text())
    check("invalid_count", metrics["invalid_count"], EXPECTED_INVALID_COUNT, failures)
    spikes = [(s["service"], s["latency_ms"], s["p50_ms"]) for s in metrics["spikes"]]
    check("spikes", spikes, EXPECTED_SPIKES, failures)
    cards = [(c["service"], c["health"], c["error_rate_pct"]) for c in view["cards"]]
    check("cards", cards, EXPECTED_CARD_ORDER, failures)
    check("unhealthy_cards", [c["service"] for c in view["unhealthy_cards"]], ["auth", "api"], failures)
    check("summary", view["summary"], EXPECTED_SUMMARY, failures)
    if failures:
        print("\nE2E FAILED:\n  " + "\n  ".join(failures))
        return 1
    print("\nE2E PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
