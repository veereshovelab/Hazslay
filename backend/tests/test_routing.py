import unittest
import json
import urllib.error
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from backend.app.routing.planner import OSRMProvider, hazard_risk, plan_from_alternatives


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

    def test_invalid_route_geometry_is_never_selected(self):
        result = plan_from_alternatives([route(10, 1, [[77.0, 12.0]])], [])
        self.assertEqual(result["status"], "no_safe_route")
        self.assertIsNone(result["safe"])

    def test_non_finite_route_is_ignored(self):
        invalid = route(float("nan"), 1, [[77.0, 12.0], [77.01, 12.0]])
        valid = route(20, 3, [[77.0, 12.0], [77.01, 12.0]])
        result = plan_from_alternatives([invalid, valid], [])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["baseline"]["distance"], 20)

    def test_invalid_hazard_radius_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "radius_m"):
            plan_from_alternatives(
                [route(10, 1, [[77.0, 12.0], [77.01, 12.0]])],
                [{"lat": 12, "lon": 77, "radius_m": 0}],
            )

    def test_severe_hazard_intersection_is_hard_rejected(self):
        alternative = route(100, 10, [[77.0, 12.0], [77.01, 12.0]])
        hazard = {"name": "crossing", "lat": 12.0, "lon": 77.005, "radius_m": 100, "severity": 5, "expected_depth_cm": 40, "vehicle_wading_depth_cm": 20}
        self.assertTrue(hazard_risk(alternative, [hazard])[1])
        result = plan_from_alternatives([alternative], [hazard])
        self.assertEqual(result["status"], "no_safe_route")

    def test_shallow_zone_is_passable_to_capable_vehicle(self):
        alternative = route(100, 10, [[77.0, 12.0], [77.01, 12.0]])
        hazard = {"name": "shallow crossing", "lat": 12.0, "lon": 77.005, "radius_m": 100, "severity": 4, "expected_depth_cm": 20, "vehicle_wading_depth_cm": 35}
        risk, unsafe, crossed = hazard_risk(alternative, [hazard])
        self.assertFalse(unsafe)
        self.assertEqual(crossed, ["shallow crossing"])
        self.assertGreater(risk, 0)

    def test_osrm_request_shape_and_route_cache(self):
        payload = {"code": "Ok", "routes": [route(100, 20, [[77, 12], [77.01, 12.01]])]}

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return None

            def read(self):
                return json.dumps(payload).encode()

        provider = OSRMProvider()
        with patch("urllib.request.urlopen", return_value=Response()) as urlopen:
            provider.alternatives((12, 77), (12.01, 77.01), hazard_version=3)
            provider.alternatives((12, 77), (12.01, 77.01), hazard_version=3)
        self.assertEqual(urlopen.call_count, 1)
        query = parse_qs(urlparse(urlopen.call_args.args[0].full_url).query)
        self.assertEqual(query["alternatives"], ["3"])
        self.assertEqual(query["geometries"], ["geojson"])
        self.assertEqual(query["overview"], ["full"])

    def test_osrm_network_failure_fails_closed(self):
        provider = OSRMProvider()
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            result = provider.plan((12, 77), (12.01, 77.01), [])
        self.assertEqual(result["status"], "provider_error")
        self.assertIsNone(result["safe"])


if __name__ == "__main__":
    unittest.main()
