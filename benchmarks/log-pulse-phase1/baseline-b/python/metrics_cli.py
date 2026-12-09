"""Thin I/O adapter around metrics_core (not part of the pure core).

stdin:  {"entries": [LogEntry, ...], "invalid_count": N}   (output of parse_cli)
stdout: [ServiceMetric, ...]
"""

import json
import sys

from metrics_core import compute_service_metrics


def main() -> int:
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict) or "entries" not in payload:
        raise ValueError('expected a JSON object with an "entries" list')
    json.dump(compute_service_metrics(payload["entries"]), sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
