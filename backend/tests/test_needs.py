import unittest

from backend.app.needs.assessor import assess_line


class NeedsAssessmentTests(unittest.TestCase):
    def test_group_rates_buffer_inventory_and_stockout(self):
        result = assess_line(
            "camp", "WATER", {"adult": 10, "child": 2},
            on_hand=100, inbound=25, horizon_days=2, buffer_fraction=0.25,
            criticality=5,
        )
        self.assertEqual(result["rationale"]["demand_per_day"], 170)
        self.assertEqual(result["required"], 425)
        self.assertEqual(result["shortfall"], 300)
        self.assertEqual(result["time_to_stockout_h"], 14.12)

    def test_empty_population_has_no_stockout_time(self):
        result = assess_line("camp", "WATER", {}, on_hand=0)
        self.assertEqual(result["required"], 0)
        self.assertIsNone(result["time_to_stockout_h"])

    def test_invalid_negative_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "headcounts"):
            assess_line("camp", "WATER", {"adult": -1}, on_hand=0)
        with self.assertRaisesRegex(ValueError, "integers"):
            assess_line("camp", "WATER", {"adult": 1.5}, on_hand=0)
        with self.assertRaisesRegex(ValueError, "on_hand"):
            assess_line("camp", "WATER", {"adult": 1}, on_hand=-1)
        with self.assertRaisesRegex(ValueError, "buffer_fraction"):
            assess_line("camp", "WATER", {"adult": 1}, on_hand=0, buffer_fraction=-1)


if __name__ == "__main__":
    unittest.main()
