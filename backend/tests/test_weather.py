import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.weather.features import extract_features, load_thresholds
from backend.app.weather.scenario import ScenarioProvider
from backend.app.weather.state_machine import ThreatStateMachine
from backend.app.agents.sentinel import SentinelAgent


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

    def test_google_visibility_and_wind_units_are_normalized(self):
        payload = {
            "forecastHours": [{
                "interval": {"startTime": "2026-12-10T00:00:00Z"},
                "precipitation": {"qpf": {"quantity": {"value": 1, "unit": "INCHES"}}},
                "visibility": {"unit": "KILOMETERS", "distance": 11},
                "wind": {"gust": {"value": 10, "unit": "MILES_PER_HOUR"}},
            }]
        }
        features = extract_features(payload)
        self.assertEqual(features["rain_accumulation_mm"]["1h"], 25.4)
        self.assertEqual(features["visibility_m"], 11000)
        self.assertEqual(features["gust_kmh"], 16.1)

    def test_malformed_and_empty_forecasts(self):
        with self.assertRaisesRegex(ValueError, "forecastHours"):
            extract_features({"forecastHours": ["not an hour"]})
        with self.assertRaisesRegex(ValueError, "visibility"):
            extract_features({"forecastHours": [{
                "interval": {"startTime": "2026-12-10T00:00:00Z"},
                "visibility": {"unit": "LIGHTYEARS", "distance": 1},
            }]})
        with self.assertRaisesRegex(ValueError, "qpf.quantity"):
            extract_features({"forecastHours": [{
                "interval": {"startTime": "2026-12-10T00:00:00Z"},
                "precipitation": {"qpf": {"quantity": "bad"}},
            }]})
        with self.assertRaisesRegex(ValueError, "finite"):
            extract_features({"forecastHours": [{
                "interval": {"startTime": "2026-12-10T00:00:00Z"},
                "precipitation": {"qpf": {"quantity": {"value": float("nan"), "unit": "MILLIMETERS"}}},
            }]})
        empty_provider = ScenarioProvider.__new__(ScenarioProvider)
        empty_provider.template = {"forecastHours": []}
        self.assertEqual(empty_provider.forecast()["forecastHours"], [])

    def test_replay_sentinel_is_validated_and_keeps_rule_guard(self):
        class ReplayClient:
            def complete(self, compact_input):
                return {
                    "level": "WATCH", "threat_type": "flood", "trend": "worsening",
                    "confidence": 0.75, "affected_area_hint": "Synthetic area",
                    "key_metrics": {}, "reasoning": "Rain is rising.", "recommended_actions": ["Pre-position water."],
                }, "replay"

        features = extract_features(self.provider.forecast(self.start))
        result = SentinelAgent(client=ReplayClient(), thresholds=load_thresholds()).assess(features)
        self.assertEqual(result["source"], "replay")
        self.assertFalse(result["fallback_used"])
        self.assertEqual(result["rule_level"], "WATCH")
        self.assertEqual(result["onset_at"], "2026-12-10T05:00:00Z")

    def test_invalid_sentinel_response_uses_rules_fallback(self):
        class InvalidClient:
            def complete(self, compact_input):
                return {"level": "UNKNOWN"}, "replay"

        features = extract_features(self.provider.forecast(self.start))
        result = SentinelAgent(client=InvalidClient(), thresholds=load_thresholds()).assess(features)
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["level"], "WATCH")


if __name__ == "__main__":
    unittest.main()
