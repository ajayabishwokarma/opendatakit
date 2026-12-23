import unittest
import numpy as np
import pandas as pd
from opendatakit.insights import detect_outliers, time_summary, comparison_groups, compare_groups


class InsightTests(unittest.TestCase):
    def test_iqr_flags_extreme_and_ignores_invalid(self):
        data = pd.Series([1, 1, 2, 2, 3, 3, 100, None, np.inf])
        result = detect_outliers(data)
        self.assertEqual(result.mask.tolist(), [False] * 6 + [True, False, False])
        self.assertEqual(result.valid_count, 7)

    def test_zscore_constant_and_extreme(self):
        self.assertFalse(detect_outliers(pd.Series([3, 3, 3]), "Z-score", 3).mask.any())
        result = detect_outliers(pd.Series([0] * 10 + [100]), "Z-score", 2)
        self.assertEqual(result.mask.sum(), 1)

    def test_reject_small_sample_and_threshold(self):
        for values, threshold in [([1, 2], 1.5), ([1, 2, 3, 4], 0)]:
            with self.assertRaises(ValueError):
                detect_outliers(pd.Series(values), threshold=threshold)

    def test_grouped_monthly_summary(self):
        data = pd.DataFrame({"when": ["2025-01-01", "2025-01-20", "2025-02-01", "bad"],
                             "region": ["A", "A", "B", "A"], "sales": [1., 2., 3., 999.]})
        result, excluded = time_summary(data, "when", "sales", "region")
        self.assertEqual(excluded, 1)
        self.assertEqual(result.Value.tolist(), [3., 3.])
        self.assertEqual(result.Group.tolist(), ["A", "B"])

    def test_count_with_missing_group_and_missing_sum(self):
        data = pd.DataFrame({"date": ["2025-03-01", "2025-03-02"], "grp": [None, "A"], "num": [np.nan, 2.]})
        result, _ = time_summary(data, "date", group="grp", frequency="Weekly", aggregation="Count")
        self.assertEqual(result.Value.sum(), 2)
        result, _ = time_summary(data, "date", "num", "grp")
        self.assertTrue(pd.isna(result.loc[result.Group.eq("(Missing)"), "Value"].iloc[0]))

    def test_invalid_dates_and_high_cardinality(self):
        empty, excluded = time_summary(pd.DataFrame({"date": ["bad"]}), "date", aggregation="Count")
        self.assertTrue(empty.empty)
        self.assertEqual(excluded, 1)
        with self.assertRaises(ValueError):
            time_summary(pd.DataFrame({"date": ["2025-01-01"] * 13, "group": list(range(13))}),
                         "date", group="group", aggregation="Count")

    def test_comparison_statistics_and_zero_base(self):
        data = pd.DataFrame({"group": ["A", "A", "B", "B", None], "value": [-1., 1., 4., np.inf, 99.]})
        self.assertEqual(comparison_groups(data, "group"), ["A", "B"])
        result, a, b = compare_groups(data, "group", "A", "B", "value")
        mean = result.loc[result.Statistic.eq("Mean")].iloc[0]
        self.assertEqual(mean["B − A"], 4.)
        self.assertTrue(pd.isna(mean["Change vs A (%)"]))
        self.assertEqual(len(b), 1)

    def test_empty_and_same_group(self):
        data = pd.DataFrame({"group": ["A", "B"], "value": [np.nan, 4.]})
        for a, b in [("A", "B"), ("B", "B")]:
            with self.assertRaises(ValueError):
                compare_groups(data, "group", a, b, "value")


if __name__ == "__main__":
    unittest.main()
