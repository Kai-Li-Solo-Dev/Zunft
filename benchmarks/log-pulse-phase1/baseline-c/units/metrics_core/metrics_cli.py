"""Thin I/O shell around metrics_core (not part of the pure core).

Reads parse_cli JSON (`{"entries": [...], "invalid_count": N}`) from stdin and prints
`{"metrics": [ServiceMetric...], "spikes": [...], "invalid_count": N}` as JSON.
"""

import json
import sys

from metrics_core import compute_service_metrics, detect_latency_spikes

DEFAULT_SPIKE_MULTIPLIER_X10 = 20


def main() -> int:
    payload = json.load(sys.stdin)
    entries = payload["entries"]
    result = {
        "metrics": compute_service_metrics(entries),
        "spikes": detect_latency_spikes(entries, DEFAULT_SPIKE_MULTIPLIER_X10),
        "invalid_count": payload["invalid_count"],
    }
    json.dump(result, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
