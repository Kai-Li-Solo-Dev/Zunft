import copy

import pytest

from metrics_core import compute_service_metrics, detect_latency_spikes, percentile_ms


def entry(service="auth", level="INFO", status=200, latency_ms=10, timestamp="2026-04-10T12:00:00Z"):
    return {"timestamp": timestamp, "level": level, "service": service, "status": status, "latency_ms": latency_ms}


# ---------- percentile_ms ----------

def test_percentile_single_value():
    assert percentile_ms([1200], 50) == 1200
    assert percentile_ms([1200], 95) == 1200


def test_percentile_nearest_rank():
    vals = list(range(1, 11))  # 1..10
    assert percentile_ms(vals, 50) == 5
    assert percentile_ms(vals, 95) == 10
    assert percentile_ms(vals, 1) == 1
    assert percentile_ms(vals, 100) == 10
    assert percentile_ms([40, 10, 30, 20], 50) == 20  # unsorted input


def test_percentile_is_exact_without_float_error():
    # float math gives ceil(0.07 * 100) == 8; exact nearest rank is the 7th value
    assert percentile_ms(list(range(1, 101)), 7) == 7
    assert percentile_ms(list(range(1, 101)), 95) == 95


def test_percentile_does_not_mutate_input():
    vals = [3, 1, 2]
    percentile_ms(vals, 50)
    assert vals == [3, 1, 2]


@pytest.mark.parametrize("latencies", [[], None, (1, 2), [1, -1], [1, True], [1.0], ["1"]])
def test_percentile_rejects_bad_latencies(latencies):
    with pytest.raises(ValueError):
        percentile_ms(latencies, 50)


@pytest.mark.parametrize("pct", [0, 101, -5, True, 50.0, "50", None])
def test_percentile_rejects_bad_pct(pct):
    with pytest.raises(ValueError):
        percentile_ms([1, 2, 3], pct)


# ---------- compute_service_metrics ----------

def test_seam_dry_run():
    e = entry(level="ERROR", status=503, latency_ms=1200)
    assert compute_service_metrics([e]) == [
        {"service": "auth", "total": 1, "error_count": 1, "error_rate_bps": 10000, "p50_ms": 1200, "p95_ms": 1200}
    ]


def test_empty_entries():
    assert compute_service_metrics([]) == []


def test_groups_sorted_and_error_rule():
    entries = [
        entry("web", "INFO", 200, 10),
        entry("api", "ERROR", 200, 20),   # error by level
        entry("api", "INFO", 500, 30),    # error by status
        entry("api", "WARN", 499, 40),    # not an error
        entry("web", "DEBUG", 404, 50),
    ]
    result = compute_service_metrics(entries)
    assert [m["service"] for m in result] == ["api", "web"]
    api, web = result
    assert api == {"service": "api", "total": 3, "error_count": 2, "error_rate_bps": 6667, "p50_ms": 30, "p95_ms": 40}
    assert web == {"service": "web", "total": 2, "error_count": 0, "error_rate_bps": 0, "p50_ms": 10, "p95_ms": 50}


def test_error_rate_example_five_percent():
    entries = [entry(latency_ms=i) for i in range(19)] + [entry(level="ERROR", latency_ms=1)]
    assert compute_service_metrics(entries)[0]["error_rate_bps"] == 500


def test_error_rate_uses_python_round():
    # 1/3 -> 3333.33 -> 3333 ; 2/3 -> 6666.67 -> 6667
    assert compute_service_metrics([entry(level="ERROR")] + [entry()] * 2)[0]["error_rate_bps"] == 3333
    # exact .5 follows Python's round() (half to even): 1/20000 -> 0.5 -> 0
    many = [entry(level="ERROR")] + [entry()] * 19999
    assert compute_service_metrics(many)[0]["error_rate_bps"] == 0


def test_input_not_mutated():
    entries = [entry(), entry("b")]
    before = copy.deepcopy(entries)
    compute_service_metrics(entries)
    assert entries == before


@pytest.mark.parametrize(
    "bad",
    [
        "notadict",
        {"level": "INFO", "status": 200, "latency_ms": 1},
        entry(service=""),
        entry(service=5),
        entry(level="info"),
        entry(level="TRACE"),
        entry(status=99),
        entry(status=600),
        entry(status=True),
        entry(status=200.0),
        entry(latency_ms=-1),
        entry(latency_ms=False),
        entry(latency_ms="5"),
    ],
)
def test_compute_rejects_invalid_entries(bad):
    with pytest.raises(ValueError):
        compute_service_metrics([entry(), bad])


@pytest.mark.parametrize("bad", [None, {}, (entry(),), "x"])
def test_compute_rejects_non_list(bad):
    with pytest.raises(ValueError):
        compute_service_metrics(bad)


# ---------- detect_latency_spikes ----------

def test_spikes_basic_and_sorted():
    entries = [
        entry("api", latency_ms=100, timestamp="2026-04-10T12:00:01Z"),
        entry("api", latency_ms=100, timestamp="2026-04-10T12:00:02Z"),
        entry("api", latency_ms=300, timestamp="2026-04-10T12:00:04Z"),
        entry("api", latency_ms=300, timestamp="2026-04-10T12:00:03Z"),
        entry("web", latency_ms=10, timestamp="2026-04-10T12:00:00Z"),
        entry("web", latency_ms=10, timestamp="2026-04-10T12:00:00Z"),
        entry("web", latency_ms=300, timestamp="2026-04-10T12:00:00Z"),
    ]
    spikes = detect_latency_spikes(entries, 20)
    # api p50 = 100 (threshold > 200), web p50 = 10 (threshold > 20)
    assert [(s["latency_ms"], s["service"], s["timestamp"]) for s in spikes] == [
        (300, "api", "2026-04-10T12:00:03Z"),
        (300, "api", "2026-04-10T12:00:04Z"),
        (300, "web", "2026-04-10T12:00:00Z"),
    ]
    assert [s["p50_ms"] for s in spikes] == [100, 100, 10]


def test_spike_threshold_is_strict():
    entries = [entry(latency_ms=100), entry(latency_ms=100), entry(latency_ms=150), entry(latency_ms=151)]
    # p50 = 100, 1.5x -> strictly greater than 150
    assert [s["latency_ms"] for s in detect_latency_spikes(entries, 15)] == [151]


def test_spike_multiplier_10_means_above_p50():
    entries = [entry(latency_ms=v) for v in (1, 2, 3)]
    assert [s["latency_ms"] for s in detect_latency_spikes(entries, 10)] == [3]


def test_spikes_zero_p50():
    entries = [entry(latency_ms=0), entry(latency_ms=0), entry(latency_ms=0), entry(latency_ms=1)]
    spikes = detect_latency_spikes(entries, 20)
    assert [(s["latency_ms"], s["p50_ms"]) for s in spikes] == [(1, 0)]


def test_spikes_return_copies():
    entries = [entry(latency_ms=1), entry(latency_ms=1), entry(latency_ms=100)]
    before = copy.deepcopy(entries)
    spikes = detect_latency_spikes(entries, 20)
    spikes[0]["latency_ms"] = -1
    assert entries == before
    assert "p50_ms" not in entries[2]


def test_spikes_empty():
    assert detect_latency_spikes([], 20) == []


@pytest.mark.parametrize("mult", [9, 0, -20, True, 20.0, "20", None])
def test_spikes_reject_bad_multiplier(mult):
    with pytest.raises(ValueError):
        detect_latency_spikes([entry()], mult)


def test_spikes_reject_invalid_entries():
    with pytest.raises(ValueError):
        detect_latency_spikes([entry(level="nope")], 20)
    with pytest.raises(ValueError):
        detect_latency_spikes([{k: v for k, v in entry().items() if k != "timestamp"}], 20)
