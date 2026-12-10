"""Scenario-only weather provider that reads Google hourly response JSON."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class ScenarioProvider:
    def __init__(self, scenario_path: Path) -> None:
        self.scenario_path = Path(scenario_path)
        self.template = json.loads(self.scenario_path.read_text(encoding="utf-8"))

    def forecast(self, clock_utc: Optional[datetime] = None) -> Dict[str, Any]:
        hours = self.template.get("forecastHours", [])
        if not hours:
            return {"forecastHours": [], "source": "scenario"}
        first_time = hours[0].get("forecastTime") or hours[0].get("interval", {}).get("startTime")
        now = clock_utc or datetime.fromisoformat(first_time.replace("Z", "+00:00"))
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        now = now.astimezone(timezone.utc)
        upcoming = [
            hour for hour in hours
            if datetime.fromisoformat((hour.get("forecastTime") or hour["interval"]["startTime"]).replace("Z", "+00:00")) >= now
        ]
        return {"forecastHours": upcoming, "source": "scenario"}
