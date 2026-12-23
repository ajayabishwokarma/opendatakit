import unittest
import numpy as np
import pandas as pd
from opendatakit.workspace import deep_profile, sql_query, join_datasets, forecast_series
from opendatakit.pdf_report import pdf_report


class WorkspaceTests(unittest.TestCase):
    def test_deep_profile(self):
        frame = pd.DataFrame({"a": [1, 1, None], "b": [1, 2, np.inf], "c": ["a", "b", "c"]})
        result = deep_profile(frame).set_index("column")
        self.assertIn("Constant", result.loc["a", "flags"])
        self.assertEqual(result.loc["a", "missing"], 1)
        self.assertEqual(result.loc["b", "infinite"], 1)
        self.assertIn("Unique values", result.loc["c", "flags"])
        self.assertEqual(result.loc["c", "unique_pct_of_present"], 100)

    def test_sql_aggregates_cte_and_limit(self):
        frame = pd.DataFrame({"group": ["A", "A", "B"], "value": [1, 2, 3]})
        result, truncated = sql_query(frame, 'WITH t AS (SELECT "group", SUM(value) AS total FROM dataset GROUP BY "group") SELECT * FROM t ORDER BY "group"')
        self.assertEqual(result.total.tolist(), [3, 3])
        self.assertFalse(truncated)
        result, truncated = sql_query(frame, "SELECT * FROM dataset", 2)
        self.assertEqual(len(result), 2)
        self.assertTrue(truncated)

    def test_sql_denies_writes_external_and_multiple_statements(self):
        frame = pd.DataFrame({"x": [1, 2]})
        for query in ("DELETE FROM dataset", "ATTACH DATABASE '/tmp/odk.db' AS x", "PRAGMA database_list", "SELECT * FROM sqlite_master", "SELECT load_extension('test')", "SELECT 1; SELECT 2"):
            with self.subTest(query=query), self.assertRaises(ValueError):
                sql_query(frame, query)
        self.assertEqual(frame.x.tolist(), [1, 2])

    def test_sql_case_collision(self):
        with self.assertRaises(ValueError):
            sql_query(pd.DataFrame({"A": [1], "a": [2]}), "SELECT * FROM dataset")

    def test_join_left_and_outer(self):
        left = pd.DataFrame({"k": [1, 1, 2], "v": [2, 3, 4]})
        right = pd.DataFrame({"id": [1, 3], "v": ["a", "b"]})
        result, relation = join_datasets(left, right, ["k"], ["id"])
        self.assertEqual(relation, "many_to_one")
        self.assertEqual(len(result), 3)
        self.assertEqual(result.v_right.iloc[0], "a")
        self.assertTrue(pd.isna(result.v_right.iloc[2]))
        self.assertEqual(len(join_datasets(left, right, ["k"], ["id"], "outer")[0]), 4)
        self.assertEqual(list(left.columns), ["k", "v"])

    def test_join_rejects_many_many_and_missing(self):
        left = pd.DataFrame({"k": [1, 1]})
        with self.assertRaisesRegex(ValueError, "Many-to-many"):
            join_datasets(left, left, ["k"], ["k"])
        with self.assertRaisesRegex(ValueError, "missing"):
            join_datasets(left, pd.DataFrame({"k": [None]}), ["k"], ["k"])

    def test_forecast_exact_trend_and_baseline(self):
        frame = pd.DataFrame({"date": pd.date_range("2025-01-01", periods=10, freq="MS"), "y": np.arange(10.) * 2 + 1})
        result = forecast_series(frame, "date", "y", horizon=2)
        np.testing.assert_allclose(result.forecast.Forecast, [21, 23])
        self.assertAlmostEqual(result.mae, 0)
        self.assertEqual(result.test_periods, 2)
        self.assertAlmostEqual(result.baseline_mae, 3)
        naive = forecast_series(frame, "date", "y", method="Last observation", horizon=2)
        self.assertEqual(naive.forecast.Forecast.tolist(), [19, 19])
        self.assertEqual(naive.mae, naive.baseline_mae)

    def test_forecast_gaps_short_and_invalid(self):
        frame = pd.DataFrame({"date": pd.date_range("2025-01-01", periods=10, freq="MS"), "y": np.arange(10.)})
        with self.assertRaisesRegex(ValueError, "missing calendar"):
            forecast_series(frame.drop(index=3), "date", "y")
        with self.assertRaisesRegex(ValueError, "six"):
            forecast_series(frame.head(5), "date", "y")
        frame.loc[3, "y"] = np.nan
        with self.assertRaisesRegex(ValueError, "finite aggregate"):
            forecast_series(frame, "date", "y")

    def test_pdf_valid_and_sections(self):
        frame = pd.DataFrame({"private": ["<secret>"], "measure": [4]})
        data = pdf_report(frame, "Example <title>", "sample.csv")
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        self.assertTrue(pdf_report(frame, "Example", "sample.csv", ["Data preview"]).startswith(b"%PDF"))
        with self.assertRaises(ValueError):
            pdf_report(frame, "Example", "sample.csv", [])
