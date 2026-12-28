from __future__ import annotations

import timeit
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.core.route_parser import summarize_route


payload = {
    "route": {
        "paths": [{"distance": "4200", "duration": "900", "steps": [{"polyline": ";".join(f"{116.3 + i / 100000:.6f},{39.9 + i / 100000:.6f}" for i in range(250))}]}]
    }
}


def main() -> None:
    runs = 1000
    elapsed = timeit.timeit(lambda: summarize_route("driving", payload), number=runs)
    print(f"runs={runs} seconds={elapsed:.6f} ops_per_second={runs / elapsed:.1f}")


if __name__ == "__main__":
    main()
