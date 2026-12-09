import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from metrics_core import (  # noqa: E402
    compute_service_metrics,
    detect_latency_spikes,
    percentile_ms,
)


def entry(service="api", level="INFO", status=200, latency_ms=10, timestamp="2024-03-01T12:00:00Z"):
    return {
        "timestamp": timestamp,
        "level": level,
        "service": service,
        "status": status,
        "latency_ms": latency_ms,
    }


# --- percentile_ms ----------------------------------------------------------

class TestPercentile:
    def test_single_value(self):
        assert percentile_ms([42], 1) == 42
        assert percentile_ms([42], 100) == 42

    def test_nearest_rank(self):
        vals = [50, 10, 40, 20, 30]  # unsorted on purpose
        assert percentile_ms(vals, 50) == 30   # ceil(2.5)=3 -> idx 2
        assert percentile_ms(vals, 20) == 10   # ceil(1.0)=1 -> idx 0
        assert percentile_ms(vals, 21) == 20   # ceil(1.05)=2 -> idx 1
        assert percentile_ms(vals, 95) == 50
        assert percentile_ms(vals, 100) == 50
        assert percentile_ms(vals, 1) == 10

    def test_does_not_mutate_input(self):
        vals = [3, 1, 2]
        percentile_ms(vals, 50)
        assert vals == [3, 1, 2]

    def test_exact_integer_rank_no_float_drift(self):
        # 7/100*100 == 7.000000000000001 in floats; exact nearest rank is 7 -> idx 6.
        vals = list(range(100))
        assert percentile_ms(vals, 7) == 6
        assert percentile_ms(list(range(20)), 95) == 18

    @pytest.mark.parametrize("latencies", [[], None, (1, 2), [1, -1], [1, 1.5], [True], ["1"]])
    def test_rejects_bad_latencies(self, latencies):
        with pytest.raises(ValueError):
            percentile_ms(latencies, 50)

    @pytest.mark.parametrize("pct", [0, 101, -5, 50.0, True, "50", None])
    def test_rejects_bad_pct(self, pct):
        with pytest.raises(ValueError):
            percentile_ms([1, 2, 3], pct)


# --- compute_service_metrics -------------------------------------------------

class TestComputeServiceMetrics:
    def test_empty(self):
        assert compute_service_metrics([]) == []

    def test_groups_sorts_and_computes(self):
        entries = [
            entry("web", latency_ms=100),
            entry("api", latency_ms=10),
            entry("api", level="ERROR", latency_ms=20),
            entry("api", status=503, latency_ms=30),
            entry("api", status=404, latency_ms=40),
        ]
        assert compute_service_metrics(entries) == [
            {"service": "api", "total": 4, "error_count": 2, "error_rate_bps": 5000, "p50_ms": 20, "p95_ms": 40},
            {"service": "web", "total": 1, "error_count": 0, "error_rate_bps": 0, "p50_ms": 100, "p95_ms": 100},
        ]

    def test_error_rate_rounding(self):
        # 1/3 -> 3333.33 -> 3333 ; 2/3 -> 6666.67 -> 6667
        e1 = [entry(level="ERROR")] + [entry()] * 2
        assert compute_service_metrics(e1)[0]["error_rate_bps"] == 3333
        e2 = [entry(level="ERROR")] * 2 + [entry()]
        assert compute_service_metrics(e2)[0]["error_rate_bps"] == 6667

    def test_error_rate_half_matches_python_round(self):
        # 1 error / 20000 total = 0.5 bps exactly; Python round() -> 0 (half-to-even)
        entries = [entry(level="ERROR")] + [entry()] * 19_999
        assert compute_service_metrics(entries)[0]["error_rate_bps"] == round(1 * 10000 / 20000) == 0
        # 3 errors / 20000 = 1.5 -> 2
        entries = [entry(level="ERROR")] * 3 + [entry()] * 19_997
        assert compute_service_metrics(entries)[0]["error_rate_bps"] == round(3 * 10000 / 20000) == 2

    def test_all_errors(self):
        out = compute_service_metrics([entry(status=500), entry(level="ERROR", status=599)])
        assert out[0]["error_rate_bps"] == 10000

    def test_ignores_extra_keys_and_does_not_mutate(self):
        e = entry()
        e["extra"] = "x"
        snapshot = dict(e)
        compute_service_metrics([e])
        assert e == snapshot

    @pytest.mark.parametrize(
        "bad",
        [
            None,
            {"not": "a list"},
            (entry(),),
            [None],
            ["string"],
            [entry(service="")],
            [entry(service=5)],
            [entry(level="info")],
            [entry(level="TRACE")],
            [entry(status=99)],
            [entry(status=600)],
            [entry(status=True)],
            [entry(status=200.0)],
            [entry(status="200")],
            [entry(latency_ms=-1)],
            [entry(latency_ms=1.5)],
            [entry(latency_ms=False)],
            [{"service": "api", "level": "INFO", "status": 200}],  # missing latency_ms
        ],
    )
    def test_rejects_invalid(self, bad):
        with pytest.raises(ValueError):
            compute_service_metrics(bad)


# --- detect_latency_spikes ---------------------------------------------------

class TestDetectLatencySpikes:
    def test_basic_and_sorting(self):
        entries = [
            entry("api", latency_ms=10, timestamp="2024-03-01T12:00:00Z"),
            entry("api", latency_ms=10, timestamp="2024-03-01T12:00:01Z"),
            entry("api", latency_ms=50, timestamp="2024-03-01T12:00:03Z"),
            entry("api", latency_ms=50, timestamp="2024-03-01T12:00:02Z"),
            entry("db", latency_ms=100, timestamp="2024-03-01T12:00:04Z"),
            entry("db", latency_ms=100, timestamp="2024-03-01T12:00:05Z"),
            entry("db", latency_ms=500, timestamp="2024-03-01T12:00:06Z"),
        ]
        # api p50 = sorted [10,10,50,50] idx ceil(2)-1=1 -> 10; threshold 2.0x -> > 20
        # db  p50 = [100,100,500] idx ceil(1.5)-1=1 -> 100; threshold > 200
        spikes = detect_latency_spikes(entries, 20)
        assert [(s["service"], s["latency_ms"], s["timestamp"], s["p50_ms"]) for s in spikes] == [
            ("db", 500, "2024-03-01T12:00:06Z", 100),
            ("api", 50, "2024-03-01T12:00:02Z", 10),
            ("api", 50, "2024-03-01T12:00:03Z", 10),
        ]

    def test_strictly_greater(self):
        entries = [entry(latency_ms=10), entry(latency_ms=10), entry(latency_ms=20)]
        # p50 = 10; 20*10 = 200 is not > 10*20 = 200
        assert detect_latency_spikes(entries, 20) == []
        # 1.5x -> 200 > 150
        assert [s["latency_ms"] for s in detect_latency_spikes(entries, 15)] == [20]

    def test_multiplier_one_x(self):
        entries = [entry(latency_ms=1), entry(latency_ms=2), entry(latency_ms=3)]
        assert [s["latency_ms"] for s in detect_latency_spikes(entries, 10)] == [3]

    def test_p50_zero_any_positive_is_spike(self):
        entries = [entry(latency_ms=0), entry(latency_ms=0), entry(latency_ms=0), entry(latency_ms=1)]
        spikes = detect_latency_spikes(entries, 1000)
        assert [(s["latency_ms"], s["p50_ms"]) for s in spikes] == [(1, 0)]

    def test_returns_copies(self):
        entries = [entry(latency_ms=1), entry(latency_ms=100)]
        spikes = detect_latency_spikes(entries, 10)
        assert spikes[0]["p50_ms"] == 1
        assert "p50_ms" not in entries[1]
        spikes[0]["latency_ms"] = -999
        assert entries[1]["latency_ms"] == 100

    def test_empty(self):
        assert detect_latency_spikes([], 20) == []

    @pytest.mark.parametrize("mult", [9, 0, -10, True, 20.0, "20", None])
    def test_rejects_bad_multiplier(self, mult):
        with pytest.raises(ValueError):
            detect_latency_spikes([entry()], mult)

    def test_rejects_invalid_entries(self):
        with pytest.raises(ValueError):
            detect_latency_spikes([entry(status=42)], 20)

    def test_rejects_missing_timestamp(self):
        bad = entry()
        del bad["timestamp"]
        with pytest.raises(ValueError):
            detect_latency_spikes([bad, entry(latency_ms=999)], 20)
