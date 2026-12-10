import unittest

from backend.app.routing.planner import plan_from_alternatives


def route(distance, duration, coordinates):
    return {"distance": distance, "duration": duration, "geometry": {"coordinates": coordinates}}


class RouteSelectionTests(unittest.TestCase):
    def test_shortest_baseline_and_low_risk_route_selection(self):
        alternatives = [
            route(1000, 600, [[77.0, 12.0], [77.01, 12.0]]),
            route(1400, 700, [[77.0, 12.0], [77.005, 12.01], [77.01, 12.0]]),
        ]
        hazards = [{"name": "low crossing", "lat": 12.0, "lon": 77.005, "radius_m": 120, "severity": 4, "expected_depth_cm": 50, "vehicle_wading_depth_cm": 10}]
        result = plan_from_alternatives(alternatives, hazards)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["baseline"]["distance"], 1000)
        self.assertEqual(result["safe"]["distance"], 1400)
        self.assertEqual(result["extra_distance_m"], 400)


if __name__ == "__main__":
    unittest.main()
