### percentile_ms
- 拿到：latencies: List[int], pct: int
- 交出：int
- 要做的事：Validate latencies is non-empty list of ints >= 0; validate pct is int with 1 <= pct <= 100; sort latencies ascending; compute idx using nearest-rank formula idx = max(0, min(len(sorted_vals) - 1, math.ceil(pct / 100 * len(sorted_vals)) - 1)); return sorted_vals[idx].
- 例子：
  - percentile_ms([100, 200, 300], 50) -> 200
  - percentile_ms([100, 200, 300], 95) -> 300
  - percentile_ms([100], 50) -> 100
  - percentile_ms([100, 200, 300], 0) -> ValueError
  - percentile_ms([100, 200, 300], 101) -> ValueError
  - percentile_ms([], 50) -> ValueError
  - percentile_ms([100, -1], 50) -> ValueError
  - percentile_ms([100, True], 50) -> ValueError

### compute_service_metrics
- 拿到：entries: List[Dict]
- 交出：List[Dict]
- 要做的事：Validate entries is list of dicts; validate each dict has service (non-empty str after strip), level in {"DEBUG", "INFO", "WARN", "ERROR"}, status (int in 100..599), latency_ms (int >= 0); return [] if entries is empty; group by service sorted ascending; for each service compute total, error_count (level == "ERROR" or status >= 500), error_rate_bps (round(error_count * 10000 / total)), p50_ms (percentile_ms(latencies, 50)), p95_ms (percentile_ms(latencies, 95)); return list of service metrics dicts.
- 例子：
  - compute_service_metrics([{"service": "auth", "level": "ERROR", "status": 503, "latency_ms": 1200}]) -> [{"service": "auth", "total": 1, "error_count": 1, "error_rate_bps": 10000, "p50_ms": 1200, "p95_ms": 1200}]
  - compute_service_metrics([{"service": "auth", "level": "INFO", "status": 200, "latency_ms": 100}]) -> [{"service": "auth", "total": 1, "error_count": 0, "error_rate_bps": 0, "p50_ms": 100, "p95_ms": 100}]
  - compute_service_metrics([]) -> []
  - compute_service_metrics([{"service": "", "level": "INFO", "status": 200, "latency_ms": 100}]) -> ValueError
  - compute_service_metrics([{"service": "auth", "level": "INFO", "status": 99, "latency_ms": 100}]) -> ValueError
  - compute_service_metrics([{"service": "auth", "level": "INFO", "status": 200, "latency_ms": -1}]) -> ValueError
  - compute_service_metrics([{"service": "auth", "level": "INFO", "status": True, "latency_ms": 100}]) -> ValueError
- compare：路數 4、巢狀 2、行數 20（勝出：B）

### detect_latency_spikes
- 拿到：entries: List[Dict], multiplier_x10: int
- 交出：List[Dict]
- 要做的事：Validate multiplier_x10 is int >= 10; compute service metrics using compute_service_metrics(entries); for each entry, copy dict with p50_ms if latency_ms * 10 > p50_ms * multiplier_x10 (when p50_ms == 0, any latency_ms > 0 counts as spike); sort copied dicts by (-latency_ms, service, timestamp); return sorted list of spike dicts.
- 例子：
  - detect_latency_spikes([{"service": "auth", "level": "INFO", "status": 200, "latency_ms": 100, "timestamp": "2026-04-10T12:00:00Z"}], 10) -> []
  - detect_latency_spikes([{"service": "auth", "level": "INFO", "status": 200, "latency_ms": 1000, "timestamp": "2026-04-10T12:00:00Z"}], 10) -> [{"service": "auth", "level": "INFO", "status": 200, "latency_ms": 1000, "timestamp": "2026-04-10T12:00:00Z", "p50_ms": 100}]
  - detect_latency_spikes([{"service": "auth", "level": "INFO", "status": 200, "latency_ms": 100, "timestamp": "2026-04-10T12:00:00Z"}], 9) -> ValueError
  - detect_latency_spikes([{"service": "auth", "level": "INFO", "status": 200, "latency_ms": 100, "timestamp": "2026-04-10T12:00:00Z"}], True) -> ValueError

## Requirement Coverage
- 1: percentile_ms
- 2: compute_service_metrics
- 3: detect_latency_spikes
