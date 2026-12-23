"""Regression tests for the advanced analytics tools."""
import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal
from opendatakit.analytics import FilterRule, filter_data, pivot_summary, correlation_summary


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame({
            "region": ["East", "East", "West", None],
            "product": ["Pen", "A.B", "Pen", "Pen"],
            "sales": [2.0, 3.0, 7.0, 9.0],
            "units": [1.0, 2.0, 3.0, np.nan],
        })

    def test_filters_are_combined_and_non_destructive(self):
        original = self.data.copy()
        result = filter_data(self.data, [FilterRule("region", "Equals", "east"), FilterRule("sales", "Between", (3, 5))])
        self.assertEqual(result.sales.tolist(), [3.0])
        assert_frame_equal(self.data, original)

    def test_text_literal_and_missing(self):
        result = filter_data(self.data, [FilterRule("product", "Contains", ".")])
        self.assertEqual(result["product"].tolist(), ["A.B"])
        result = filter_data(self.data, [FilterRule("region", "Missing")])
        self.assertEqual(len(result), 1)
        self.assertEqual(len(filter_data(self.data, [FilterRule("units", "Not missing")])), 3)

    def test_invalid_range(self):
        with self.assertRaises(ValueError):
            filter_data(self.data, [FilterRule("sales", "Between", (5, 2))])

    def test_pivot_sum_and_count(self):
        result = pivot_summary(self.data, "region", measure="sales", aggregation="Sum")
        self.assertEqual(result.loc[result.region.eq("East"), "Sum of sales"].iloc[0], 5)
        result = pivot_summary(self.data, "region", "product")
        self.assertEqual(result.loc[result.region.eq("East"), "Pen"].iloc[0], 1)
        self.assertEqual(result.loc[result.region.eq("West"), "A.B"].iloc[0], 0)

    def test_pivot_keeps_missing_categories(self):
        result = pivot_summary(self.data, "region")
        self.assertIn("(Missing)", result.region.tolist())
        self.assertEqual(result["Row count"].sum(), 4)

    def test_pivot_cardinality_limit(self):
        with self.assertRaises(ValueError):
            pivot_summary(pd.DataFrame({"id": range(101)}), "id")

    def test_correlation_and_counts(self):
        data = pd.DataFrame({"a": [1, 2, 3, np.inf], "b": [2, 4, 6, 5], "c": [1, 1, 1, 1]})
        matrix, counts = correlation_summary(data, ["a", "b", "c"])
        self.assertAlmostEqual(matrix.loc["a", "b"], 1)
        self.assertEqual(counts.loc["a", "b"], 3)
        self.assertTrue(np.isnan(matrix.loc["b", "c"]))

    def test_spearman_and_validation(self):
        matrix, _ = correlation_summary(self.data, ["sales", "units"], "spearman")
        self.assertAlmostEqual(matrix.loc["sales", "units"], 1)
        with self.assertRaises(ValueError):
            correlation_summary(self.data, ["sales"])


if __name__ == "__main__":
    unittest.main()
