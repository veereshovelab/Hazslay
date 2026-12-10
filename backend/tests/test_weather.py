import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.weather.features import extract_features, load_thresholds
from backend.app.weather.scenario import ScenarioProvider
from backend.app.weather.state_machine import ThreatStateMachine


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "scenarios" / "monsoon_escalation.json"


class WeatherFeatureTests(unittest.TestCase):
    def setUp(self):
        self.provider = ScenarioProvider(SCENARIO)
        first = self.provider.template["forecastHours"][0]["interval"]["startTime"]
        self.start = datetime.fromisoformat(first.replace("Z", "+00:00"))

    def test_monsoon_timing_and_accumulation(self):
        features = extract_features(self.provider.forecast(self.start))
        self.assertEqual(features["hours_to_onset"], 5.0)
        self.assertEqual(features["hours_to_peak"], 11.0)
        self.assertEqual(features["hours_to_clear"], 30.0)
        self.assertEqual(features["rain_accumulation_mm"]["24h"], 138.0)
        self.assertGreaterEqual(features["gust_kmh"], 45.0)
        self.assertGreater(features["confidence"], 0.0)

    def test_watch_warning_emergency_and_hysteresis(self):
        machine = ThreatStateMachine(load_thresholds())
        first = extract_features(self.provider.forecast(self.start))
        self.assertEqual(machine.update(first)["level"], "WATCH")
        at_warning = extract_features(self.provider.forecast(self.start + timedelta(hours=3)))
        self.assertEqual(machine.update(at_warning)["level"], "WARNING")
        at_emergency = extract_features(self.provider.forecast(self.start + timedelta(hours=10)))
        self.assertEqual(machine.update(at_emergency)["level"], "EMERGENCY")
        calm = {"rain_accumulation_mm": {"24h": 0}, "hours_to_onset": None, "current_hourly_rain_mm": 0}
        self.assertEqual(machine.update(calm)["level"], "EMERGENCY")
        self.assertEqual(machine.update(calm)["level"], "NORMAL")


if __name__ == "__main__":
    unittest.main()
