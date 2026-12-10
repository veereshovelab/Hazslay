"""Print one secret-safe Sentinel assessment for the monsoon scenario."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.agents.sentinel import SentinelAgent
from backend.app.weather.features import extract_features, load_thresholds
from backend.app.weather.scenario import ScenarioProvider


def main() -> int:
    scenario = ScenarioProvider(ROOT / "scenarios" / "monsoon_escalation.json")
    first_time = scenario.template["forecastHours"][0]["interval"]["startTime"]
    clock = datetime.fromisoformat(first_time.replace("Z", "+00:00")).astimezone(timezone.utc)
    features = extract_features(scenario.forecast(clock), load_thresholds())
    print(json.dumps(SentinelAgent(thresholds=load_thresholds()).assess(features), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
