"""One cached OSRM alternatives request for the demo corridor."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.routing.planner import OSRMProvider, plan_from_alternatives


def main() -> int:
    provider = OSRMProvider()
    alternatives = provider.alternatives((12.915, 77.483), (12.927, 77.523), hazard_version=0)
    plan = plan_from_alternatives(alternatives, [])
    print(json.dumps({
        "alternatives_received": len(alternatives),
        "baseline_distance_m": round(plan["baseline"]["distance"], 1),
        "baseline_duration_s": round(plan["baseline"]["duration"], 1),
        "safe_distance_m": round(plan["safe"]["distance"], 1),
        "safe_duration_s": round(plan["safe"]["duration"], 1),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
