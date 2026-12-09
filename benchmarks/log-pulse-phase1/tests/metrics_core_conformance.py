"""Neutral conformance tests for Python `metrics_core`, written only from the log-pulse brief.

Run: METRICS_CORE=/path/to/metrics_core.py pytest test_metrics_core_conformance.py
Tests marked `policy` depend on an ambiguous reading of the brief and are reported separately.
"""
import copy
import importlib.util
import os

import pytest
from hypothesis import given, settings, strategies as st

_spec = importlib.util.spec_from_file_location("metrics_core_under_test", os.environ["METRICS_CORE"])
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)


def ent(service="api", level="INFO", status=200, latency_ms=10, ts="2026-12-10T04:40:00Z"):
    return {"timestamp": ts, "level": level, "service": service, "status": status, "latency_ms": latency_ms}


# ---------------- percentile_ms ----------------
class TestPercentile:
    @pytest.mark.parametrize("pct,expected", [(1, 10), (20, 10), (21, 20), (50, 30), (95, 50), (100, 50)])
    def test_nearest_rank(self, pct, expected):
        assert M.percentile_ms([50, 10, 40, 30, 20], pct) == expected

    def test_single_value(self):
        assert M.percentile_ms([7], 1) == 7 and M.percentile_ms([7], 100) == 7

    def test_duplicates_and_zero(self):
        assert M.percentile_ms([0, 0, 0, 5], 50) == 0
        assert M.percentile_ms([0, 0, 0, 5], 95) == 5

    @pytest.mark.parametrize("lat", [[], None, (1, 2), [1, -1], [1, True], [1, 2.0], [1, "2"]])
    def test_rejects_bad_latencies(self, lat):
        with pytest.raises(ValueError):
            M.percentile_ms(lat, 50)

    @pytest.mark.parametrize("pct", [0, 101, -5, True, 50.0, "50", None])
    def test_rejects_bad_pct(self, pct):
        with pytest.raises(ValueError):
            M.percentile_ms([1, 2, 3], pct)

    @pytest.mark.policy
    def test_does_not_mutate_input(self):
        lat = [3, 1, 2]
        M.percentile_ms(lat, 50)
        assert lat == [3, 1, 2]

    @pytest.mark.policy
    def test_exact_rank_not_float_rounding(self):
        # Brief says "exact nearest-rank" but also gives math.ceil(pct / 100 * n), which in floating point
        # gives ceil(7.000000000000001) = 8 for pct=7, n=100. Exact nearest-rank gives rank 7 -> value 6.
        assert M.percentile_ms(list(range(100)), 7) == 6

    @settings(max_examples=200, deadline=None)
    @given(st.lists(st.integers(0, 10**6), min_size=1, max_size=60), st.integers(1, 100))
    def test_property_result_is_member_and_monotonic(self, lat, pct):
        v = M.percentile_ms(lat, pct)
        assert v in lat
        if pct < 100:
            assert v <= M.percentile_ms(lat, pct + 1)


# ---------------- compute_service_metrics ----------------
class TestComputeMetrics:
    def test_empty(self):
        assert M.compute_service_metrics([]) == []

    def test_groups_sorts_and_computes(self):
        entries = [
            ent("web", "INFO", 200, 100), ent("api", "ERROR", 200, 30), ent("web", "INFO", 503, 300),
            ent("api", "INFO", 200, 10), ent("api", "WARN", 404, 20), ent("web", "DEBUG", 200, 200),
        ]
        out = M.compute_service_metrics(entries)
        assert [m["service"] for m in out] == ["api", "web"]
        api, web = out
        assert api["total"] == 3 and api["error_count"] == 1 and api["error_rate_bps"] == 3333
        assert api["p50_ms"] == 20 and api["p95_ms"] == 30
        assert web["total"] == 3 and web["error_count"] == 1 and web["p50_ms"] == 200 and web["p95_ms"] == 300

    def test_output_has_exact_contract_keys(self):
        out = M.compute_service_metrics([ent()])
        assert set(out[0]) == {"service", "total", "error_count", "error_rate_bps", "p50_ms", "p95_ms"}
        assert all(type(out[0][k]) is int for k in ("total", "error_count", "error_rate_bps", "p50_ms", "p95_ms"))

    def test_error_rate_rounding_bps(self):
        # 2 / 3 -> 6666.67 -> 6667
        out = M.compute_service_metrics([ent(status=500), ent(status=500), ent()])
        assert out[0]["error_rate_bps"] == 6667

    @pytest.mark.policy
    def test_error_rate_half_uses_python_round(self):
        # 1 error / 32 -> 312.5 bps. Brief writes Python `round(...)`, which gives 312 (banker's rounding).
        entries = [ent(status=500)] + [ent() for _ in range(31)]
        assert M.compute_service_metrics(entries)[0]["error_rate_bps"] == 312

    def test_all_errors_is_10000(self):
        assert M.compute_service_metrics([ent(level="ERROR"), ent(status=599)])[0]["error_rate_bps"] == 10000

    @pytest.mark.parametrize("bad", [
        {"service": ""}, {"service": 5}, {"level": "info"}, {"level": "FATAL"}, {"status": 99}, {"status": 600},
        {"status": True}, {"status": 200.0}, {"latency_ms": -1}, {"latency_ms": True}, {"latency_ms": 1.5},
    ])
    def test_rejects_bad_entry(self, bad):
        e = ent()
        e.update(bad)
        with pytest.raises(ValueError):
            M.compute_service_metrics([e])

    @pytest.mark.parametrize("missing", ["service", "level", "status", "latency_ms"])
    def test_rejects_missing_field(self, missing):
        e = ent()
        del e[missing]
        with pytest.raises(ValueError):
            M.compute_service_metrics([e])

    @pytest.mark.parametrize("bad", [None, {"a": 1}, "x", [1], [None]])
    def test_rejects_non_list_of_dicts(self, bad):
        with pytest.raises(ValueError):
            M.compute_service_metrics(bad)

    def test_does_not_mutate_input(self):
        entries = [ent("b"), ent("a", status=500)]
        before = copy.deepcopy(entries)
        M.compute_service_metrics(entries)
        assert entries == before

    @settings(max_examples=150, deadline=None)
    @given(st.lists(st.tuples(st.sampled_from(["a", "b", "c"]), st.sampled_from(["DEBUG", "INFO", "WARN", "ERROR"]),
                              st.integers(100, 599), st.integers(0, 5000)), min_size=1, max_size=40))
    def test_property_totals_and_bounds(self, rows):
        entries = [ent(s, l, st_, lat) for s, l, st_, lat in rows]
        out = M.compute_service_metrics(entries)
        assert sum(m["total"] for m in out) == len(entries)
        for m in out:
            assert 0 <= m["error_rate_bps"] <= 10000
            assert m["p50_ms"] <= m["p95_ms"]
            mine = [e for e in entries if e["service"] == m["service"]]
            errs = sum(1 for e in mine if e["level"] == "ERROR" or e["status"] >= 500)
            assert m["error_count"] == errs


# ---------------- detect_latency_spikes ----------------
class TestSpikes:
    def test_spikes_sorted_with_p50(self):
        entries = [
            ent("api", latency_ms=10, ts="2026-12-10T00:00:01Z"), ent("api", latency_ms=10, ts="2026-12-10T00:00:02Z"),
            ent("api", latency_ms=10, ts="2026-12-10T00:00:03Z"), ent("api", latency_ms=50, ts="2026-12-10T00:00:05Z"),
            ent("api", latency_ms=50, ts="2026-12-10T00:00:04Z"),
            ent("web", latency_ms=100, ts="2026-12-10T00:00:01Z"), ent("web", latency_ms=100, ts="2026-12-10T00:00:02Z"),
            ent("web", latency_ms=500, ts="2026-12-10T00:00:03Z"),
        ]
        out = M.detect_latency_spikes(entries, 20)
        assert [(o["service"], o["latency_ms"], o["timestamp"][-3:-1]) for o in out] == [
            ("web", 500, "03"), ("api", 50, "04"), ("api", 50, "05")]
        assert [o["p50_ms"] for o in out] == [100, 10, 10]

    def test_threshold_is_strict(self):
        # p50 = 10, multiplier 2.0x -> threshold 20; latency 20 is NOT a spike, 21 is.
        entries = [ent(latency_ms=10), ent(latency_ms=10), ent(latency_ms=20), ent(latency_ms=21, ts="2026-12-10T00:00:09Z")]
        out = M.detect_latency_spikes(entries, 20)
        assert [o["latency_ms"] for o in out] == [21]

    def test_multiplier_1x(self):
        entries = [ent(latency_ms=1), ent(latency_ms=2), ent(latency_ms=3)]
        assert [o["latency_ms"] for o in M.detect_latency_spikes(entries, 10)] == [3]

    def test_p50_zero_any_positive_is_spike(self):
        entries = [ent(latency_ms=0), ent(latency_ms=0), ent(latency_ms=0), ent(latency_ms=1, ts="2026-12-10T00:00:09Z")]
        out = M.detect_latency_spikes(entries, 50)
        assert [o["latency_ms"] for o in out] == [1] and out[0]["p50_ms"] == 0

    def test_returns_copies(self):
        entries = [ent(latency_ms=1), ent(latency_ms=1), ent(latency_ms=100, ts="2026-12-10T00:00:09Z")]
        before = copy.deepcopy(entries)
        out = M.detect_latency_spikes(entries, 20)
        assert entries == before
        out[0]["latency_ms"] = -1
        assert entries == before

    def test_empty(self):
        assert M.detect_latency_spikes([], 20) == []

    @pytest.mark.parametrize("mult", [9, 0, -10, True, 20.0, "20", None])
    def test_rejects_bad_multiplier(self, mult):
        with pytest.raises(ValueError):
            M.detect_latency_spikes([ent()], mult)

    def test_validates_entries(self):
        with pytest.raises(ValueError):
            M.detect_latency_spikes([ent(level="info")], 20)
