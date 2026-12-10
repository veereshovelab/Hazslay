import unittest

from backend.app.eval.metrics import demand_met_pct


class EvaluationMetricTests(unittest.TestCase):
    def test_demand_coverage_uses_same_demand_denominator_and_caps_overdelivery(self):
        self.assertEqual(demand_met_pct([10, 20], [8, 5]), 43.3)
        self.assertEqual(demand_met_pct([10], [12]), 100.0)

    def test_zero_demand_and_invalid_inputs(self):
        self.assertEqual(demand_met_pct([0, 0], [4, 0]), 0.0)
        with self.assertRaisesRegex(ValueError, "matching lengths"):
            demand_met_pct([1], [])
        with self.assertRaisesRegex(ValueError, "finite and non-negative"):
            demand_met_pct([1], [float("nan")])


if __name__ == "__main__":
    unittest.main()
