"""Unit & 3-language end-to-end tests for log-pulse (Rust -> Python -> TypeScript)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core.metrics_core import (  # noqa: E402
    compute_service_metrics,
    detect_latency_spikes,
    percentile_ms,
)


def test_metrics_core_unit():
    assert percentile_ms([10, 20, 30, 40, 50], 50) == 30
    assert percentile_ms([10, 20, 30, 40, 50], 95) == 50
    with pytest.raises(ValueError):
        percentile_ms([], 50)
    with pytest.raises(ValueError):
        percentile_ms([True, 10], 50)

    entries = [
        {"timestamp": "2026-04-10T12:00:00Z", "level": "INFO", "service": "auth", "status": 200, "latency_ms": 100},
        {"timestamp": "2026-04-10T12:00:01Z", "level": "INFO", "service": "auth", "status": 200, "latency_ms": 100},
        {"timestamp": "2026-04-10T12:00:02Z", "level": "ERROR", "service": "auth", "status": 503, "latency_ms": 1200},
    ]
    metrics = compute_service_metrics(entries)
    assert metrics == [
        {
            "service": "auth",
            "total": 3,
            "error_count": 1,
            "error_rate_bps": 3333,
            "p50_ms": 100,
            "p95_ms": 1200,
        }
    ]
    spikes = detect_latency_spikes(entries, 20)
    assert len(spikes) == 1 and spikes[0]["latency_ms"] == 1200 and spikes[0]["p50_ms"] == 100


def test_three_language_end_to_end_pipeline():
    rustc = shutil.which("rustc")
    node = shutil.which("node")
    if not rustc or not node:
        pytest.skip("rustc and node required for 3-language E2E test")

    sample_logs = "\n".join([
        "2026-04-10T12:00:00Z|ERROR|auth|503|1200",
        "2026-04-10T12:00:01Z|INFO|auth|200|80",
        "2026-04-10T12:00:02Z|INFO|search|200|40",
        "2026-04-10T12:00:03Z|WARN|billing|200|450",
        "   ",
        "bad-corrupt-line",
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        rust_bin = Path(tmpdir) / "log_pulse_rust"
        comp = subprocess.run(
            [rustc, "--edition", "2021", str(ROOT / "rust_cli.rs"), "-o", str(rust_bin)],
            capture_output=True, text=True, check=False,
        )
        assert comp.returncode == 0, comp.stderr

        # Stage 1: Rust parse_core
        r_run = subprocess.run(
            [str(rust_bin)], input=sample_logs, capture_output=True, text=True, check=True
        )
        parsed = json.loads(r_run.stdout)
        assert parsed["invalid_count"] == 1 and len(parsed["entries"]) == 4

        # Stage 2: Python metrics_core
        metrics = compute_service_metrics(parsed["entries"])
        assert [m["service"] for m in metrics] == ["auth", "billing", "search"]

        # Stage 3: TypeScript view_core
        ts_run = subprocess.run(
            [node, str(ROOT / "test_view_core.ts"), "--stdin"],
            input=json.dumps(metrics), capture_output=True, text=True, check=True,
        )
        view = json.loads(ts_run.stdout)
        assert view["summary"] == {
            "total_services": 3,
            "total_requests": 4,
            "critical_count": 1,
            "degraded_count": 1,
            "healthy_count": 1,
            "overall_health": "critical",
        }
        assert [c["service"] for c in view["cards"]] == ["auth", "billing", "search"]
