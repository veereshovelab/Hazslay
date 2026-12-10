import unittest

from pydantic import ValidationError

from backend.app import main


class ApiAndSimulationTests(unittest.TestCase):
    def setUp(self):
        main.reset_sim()

    def tearDown(self):
        main.reset_sim()

    def test_advance_and_hazard_request_bounds(self):
        self.assertEqual(main.AdvanceRequest(hours=1).hours, 1)
        with self.assertRaises(ValidationError):
            main.AdvanceRequest(hours=49)
        with self.assertRaises(ValidationError):
            main.InjectHazardRequest(lat=13.5, lon=77.5)
        with self.assertRaises(ValidationError):
            main.InjectHazardRequest(lat=12.9, lon=77.5, radius_m=0)

    def test_advance_inject_reroute_and_reset_are_repeatable(self):
        state = main.advance_sim(main.AdvanceRequest(hours=3))
        self.assertEqual(state["threat"]["level"], "WARNING")
        main.start_sim()
        injected = main.inject_hazard(main.InjectHazardRequest())
        self.assertEqual(injected["sim"]["hazard_version"], 2)
        self.assertTrue(all(vehicle["status"] == "REROUTED" for vehicle in injected["vehicles"][:4]))
        previous_destinations = [vehicle["destination"][:] for vehicle in injected["vehicles"][:4]]
        reinjected = main.inject_hazard(main.InjectHazardRequest(name="second closure", lat=12.93, lon=77.50))
        self.assertEqual(reinjected["sim"]["hazard_version"], 3)
        self.assertTrue(all(vehicle["status"] == "REROUTED" for vehicle in reinjected["vehicles"][:4]))
        self.assertNotEqual(previous_destinations, [vehicle["destination"] for vehicle in reinjected["vehicles"][:4]])
        reset = main.reset_sim()
        self.assertEqual(reset["sim"]["elapsed_h"], 0)
        self.assertEqual(reset["threat"]["level"], "WATCH")
        self.assertEqual(len(reset["hazards"]), 4)
        self.assertTrue(all(vehicle["status"] == "idle" for vehicle in reset["vehicles"]))
        self.assertTrue(all("route_status" not in vehicle for vehicle in reset["vehicles"]))

    def test_comparison_metrics_are_bounded_and_complete(self):
        metrics = main._comparison_metrics()
        self.assertEqual(set(metrics["demand_met_pct"]), {"smart", "baseline"})
        self.assertTrue(all(0 <= value <= 100 for value in metrics["demand_met_pct"].values()))
        self.assertTrue(all(value >= 0 for value in metrics["km_in_hazard_zones"].values()))
        self.assertTrue(all(value >= 0 for value in metrics["time_to_first_dispatch_min"].values()))
        self.assertGreater(metrics["demand_met_pct"]["smart"], metrics["demand_met_pct"]["baseline"])


if __name__ == "__main__":
    unittest.main()
