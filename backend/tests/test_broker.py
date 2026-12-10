import unittest

from backend.app.broker.scoring import GreedyBroker, usable_stock


class GreedyBrokerTests(unittest.TestCase):
    def test_allocation_never_exceeds_stock_minus_reserve(self):
        line = {
            "facility_id": "camp-a", "item_code": "WATER", "shortfall": 200,
            "criticality": 5, "time_to_stockout_h": 24, "deadline_h": 4,
            "unit_weight_kg": 1, "unit_volume_m3": 0.001,
        }
        supplier = {
            "facility_id": "depot-near", "item_code": "WATER", "reliability": 0.95,
            "expiry_days": 200, "stock": {"qty_on_hand": 150, "qty_reserved": 20, "min_reserve_pct": 0.1},
        }
        route = {("depot-near", "camp-a"): {"eta_h": 0.5, "risk": 0.05, "distance_km": 3, "passable": True}}
        vehicle = {"id": "truck-a", "capacity_kg": 1000, "capacity_m3": 10, "cold_chain": False}
        result = GreedyBroker().allocate([line], [supplier], [vehicle], route)[0]
        self.assertEqual(usable_stock(supplier["stock"]), 130)
        self.assertEqual(result["qty"], 130)
        self.assertLessEqual(result["qty"], usable_stock(supplier["stock"]))

    def test_critical_insulin_uses_far_source_when_no_near_source_exists(self):
        line = {
            "facility_id": "camp-a", "item_code": "INSULIN", "shortfall": 2,
            "criticality": 5, "time_to_stockout_h": 24, "deadline_h": 3,
            "unit_weight_kg": 0.25, "unit_volume_m3": 0.0004,
        }
        far_source = {
            "facility_id": "kumbalgodu-far", "item_code": "INSULIN", "reliability": 0.96,
            "cold_chain_required": True, "expiry_days": 120,
            "stock": {"qty_on_hand": 200, "qty_reserved": 10, "min_reserve_pct": 0.1},
        }
        route = {("kumbalgodu-far", "camp-a"): {"eta_h": 1.5, "risk": 0.1, "distance_km": 20, "passable": True}}
        vehicle = {"id": "cold-van", "capacity_kg": 500, "capacity_m3": 5, "cold_chain": True}
        result = GreedyBroker().allocate([line], [far_source], [vehicle], route)[0]
        self.assertEqual(result["decision"], "DISPATCH_NOW")
        self.assertIn("CRITICAL_FAR_SOURCE_RULE", result["reason_codes"])

    def test_vehicle_volume_limits_quantity(self):
        line = {"facility_id": "camp", "item_code": "WATER", "shortfall": 100, "criticality": 5, "time_to_stockout_h": 24, "deadline_h": 2, "unit_weight_kg": 1, "unit_volume_m3": 1}
        supplier = {"facility_id": "depot", "item_code": "WATER", "reliability": 1, "stock": {"qty_on_hand": 100, "qty_reserved": 0, "min_reserve_pct": 0}}
        vehicle = {"id": "small-volume", "capacity_kg": 100, "capacity_m3": 10, "cold_chain": False}
        route = {("depot", "camp"): {"eta_h": 0.5, "risk": 0, "distance_km": 1, "passable": True}}
        result = GreedyBroker().allocate([line], [supplier], [vehicle], route)[0]
        self.assertEqual(result["qty"], 10)
        self.assertLessEqual(result["qty"] * line["unit_volume_m3"], vehicle["capacity_m3"])

    def test_infeasible_route_never_dispatches(self):
        line = {"facility_id": "camp", "item_code": "INSULIN", "shortfall": 2, "criticality": 5, "time_to_stockout_h": 1, "deadline_h": 2, "unit_weight_kg": .25, "unit_volume_m3": .001}
        supplier = {"facility_id": "depot", "item_code": "INSULIN", "reliability": 1, "cold_chain_required": True, "stock": {"qty_on_hand": 20, "qty_reserved": 0, "min_reserve_pct": 0}}
        vehicle = {"id": "cold-van", "capacity_kg": 20, "capacity_m3": 1, "cold_chain": True}
        routes = {("depot", "camp"): {"eta_h": .5, "risk": 1, "distance_km": 3, "passable": False}}
        result = GreedyBroker().allocate([line], [supplier], [vehicle], routes)[0]
        self.assertNotEqual(result["decision"], "DISPATCH_NOW")
        self.assertEqual(result["qty"], 0)

    def test_substitution_uses_declared_ratio_and_quality_decision(self):
        line = {"facility_id": "camp", "item_code": "RATION", "shortfall": 10, "criticality": 4, "time_to_stockout_h": 24, "deadline_h": 2, "unit_weight_kg": 1, "unit_volume_m3": .01}
        supplier = {"facility_id": "depot", "item_code": "RTE", "reliability": 1, "stock": {"qty_on_hand": 20, "qty_reserved": 0, "min_reserve_pct": 0}}
        vehicle = {"id": "truck", "capacity_kg": 100, "capacity_m3": 1, "cold_chain": False}
        routes = {("depot", "camp"): {"eta_h": .2, "risk": 0, "distance_km": 1, "passable": True}}
        broker = GreedyBroker(substitutions={"RATION": [{"item_code": "RTE", "ratio": .5, "quality_penalty": .1}]})
        result = broker.allocate([line], [supplier], [vehicle], routes)[0]
        self.assertEqual(result["decision"], "DISPATCH_WITH_SUBSTITUTE")
        self.assertEqual(result["source_item_code"], "RTE")
        self.assertEqual(result["qty"], 10)
        self.assertIn("SUBSTITUTE_SELECTED", result["reason_codes"])
        self.assertGreater(result["score_breakdown"]["substitution_quality_cost"], 0)

    def test_multiple_need_lines_share_the_same_reserve_limited_stock(self):
        def line(camp):
            return {"facility_id": camp, "item_code": "WATER", "shortfall": 80, "criticality": 5, "time_to_stockout_h": 24, "deadline_h": 2, "unit_weight_kg": 1, "unit_volume_m3": .001}

        supplier = {"facility_id": "depot", "item_code": "WATER", "reliability": 1, "stock": {"qty_on_hand": 100, "qty_reserved": 20, "min_reserve_pct": .1}}
        vehicles = [
            {"id": "truck-a", "capacity_kg": 100, "capacity_m3": 1, "cold_chain": False},
            {"id": "truck-b", "capacity_kg": 100, "capacity_m3": 1, "cold_chain": False},
        ]
        routes = {
            ("depot", "camp-a"): {"eta_h": .2, "risk": 0, "distance_km": 1, "passable": True},
            ("depot", "camp-b"): {"eta_h": .2, "risk": 0, "distance_km": 1, "passable": True},
        }
        result = GreedyBroker().allocate([line("camp-a"), line("camp-b")], [supplier], vehicles, routes)
        dispatched = sum(row["qty"] for row in result)
        self.assertEqual(dispatched, 80)
        self.assertLessEqual(dispatched, usable_stock(supplier["stock"]))


if __name__ == "__main__":
    unittest.main()
