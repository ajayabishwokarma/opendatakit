import unittest
import numpy as np
import pandas as pd
from opendatakit.advanced import linear_regression, pareto_summary, build_report


class AdvancedTests(unittest.TestCase):
    def test_perfect_regression_and_missing_pairs(self):
        frame = pd.DataFrame({"x": [0, 1, 2, 3, np.inf], "y": [2, 5, 8, 11, 99]})
        result = linear_regression(frame, "x", "y")
        self.assertAlmostEqual(result.slope, 3)
        self.assertAlmostEqual(result.intercept, 2)
        self.assertAlmostEqual(result.r_squared, 1)
        self.assertAlmostEqual(result.rmse, 0)
        self.assertEqual(len(result.rows), 4)
        self.assertTrue(np.allclose(result.rows.Residual, 0))

    def test_regression_input_validation(self):
        for x, y in [([1, 1, 1], [1, 2, 3]), ([1, 2, 3], [4, 4, 4]), ([1, 2], [2, 3])]:
            with self.assertRaises(ValueError):
                linear_regression(pd.DataFrame({"x": x, "y": y}), "x", "y")

    def test_noisy_regression(self):
        result = linear_regression(pd.DataFrame({"x": [1, 2, 3, 4], "y": [2, 4, 3, 8]}), "x", "y")
        self.assertGreater(result.rmse, 0)
        self.assertGreater(result.r_squared, 0)
        self.assertLess(result.r_squared, 1)

    def test_pareto_totals(self):
        data = pd.DataFrame({"category": ["A", "A", "B", "C", None], "value": [5., 5., 4., 1., np.nan]})
        result = pareto_summary(data, "category", "value")
        self.assertEqual(result.Category.tolist(), ["A", "B", "C"])
        self.assertAlmostEqual(result["Cumulative (%)"].iloc[-1], 100)
        self.assertAlmostEqual(result["Share (%)"].iloc[0], 1000 / 15)
        counts = pareto_summary(data, "category")
        self.assertIn("(Missing)", counts.Category.tolist())
        self.assertEqual(counts.Value.sum(), 5)

    def test_pareto_rejects_negative_and_zero(self):
        for values in [[-1., 4.], [0., 0.]]:
            with self.assertRaises(ValueError):
                pareto_summary(pd.DataFrame({"group": ["A", "B"], "amount": values}), "group", "amount")

    def test_report_escapes_html_and_omits_raw_preview(self):
        frame = pd.DataFrame({"<img src=x>": ["sensitive row", "<script>alert(1)</script>"]})
        report = build_report(frame, "<script>bad</script>", "<b>file</b>").decode()
        self.assertIn("&lt;script&gt;bad&lt;/script&gt;", report)
        self.assertNotIn("<script>", report)
        self.assertNotIn("sensitive row", report)
        self.assertIn("Content-Security-Policy", report)
        self.assertIn("Data quality", report)
        with_preview = build_report(frame, "Report", "test", ["Data preview"], 2).decode()
        self.assertIn("sensitive row", with_preview)
        self.assertNotIn("<script>", with_preview)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", with_preview)

    def test_report_preview_limit_and_empty_selection(self):
        frame = pd.DataFrame({"x": [f"record-{i:03}" for i in range(100)]})
        report = build_report(frame, "Report", "test", ["Data preview"], 100).decode()
        self.assertIn("record-049", report)
        self.assertNotIn("record-050", report)
        with self.assertRaises(ValueError):
            build_report(frame, "Report", "test", [])


if __name__ == "__main__":
    unittest.main()
