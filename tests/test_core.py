from io import BytesIO
import unittest

import pandas as pd
from pandas.testing import assert_frame_equal
from openpyxl import load_workbook

from opendatakit.core import (CleanOptions, clean_data, csv_bytes, excel_bytes, file_kind,
                              load_data, numeric_summary, overview, profile, sheet_names, unique_headers)


class CoreTests(unittest.TestCase):
    def test_csv(self):
        result = load_data(b"Name;Score\nMaya;5\n", "sample.csv", separator=";")
        self.assertEqual(result.iloc[0].tolist(), ["Maya", 5])

    def test_excel_sheet_selection(self):
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            pd.DataFrame({"x": [1]}).to_excel(writer, sheet_name="First", index=False)
            pd.DataFrame({"x": [2]}).to_excel(writer, sheet_name="Second", index=False)
        data = buffer.getvalue()
        self.assertEqual(sheet_names(data, "book.xlsx"), ["First", "Second"])
        self.assertEqual(load_data(data, "book.xlsx", sheet="Second").iloc[0, 0], 2)

    def test_invalid_uploads(self):
        for data, name in [(b"", "empty.csv"), (b"x", "bad.txt")]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                file_kind(data, name)

    def test_column_limit(self):
        with self.assertRaises(ValueError):
            load_data(",".join(f"col{i}" for i in range(201)).encode(), "wide.csv")

    def test_unique_headers(self):
        self.assertEqual(unique_headers(["A!", "a", "A", ""], True), ["a", "a_2", "a_3", "column"])

    def test_cleaning_is_non_destructive(self):
        original = pd.DataFrame({"Name ": [" A ", "A", " ", "B"], "amount": [2, 2, 8, None]})
        snapshot = original.copy(deep=True)
        cleaned, report = clean_data(original, CleanOptions(normalize_headers=True,
                                    missing="Median / mode", missing_columns=("Name ", "amount")))
        assert_frame_equal(original, snapshot)
        self.assertEqual(len(cleaned), 3)
        self.assertEqual(cleaned.isna().sum().sum(), 0)
        self.assertEqual(report["missing cells filled"], 2)
        self.assertEqual(report["duplicate rows removed"], 1)

    def test_numeric_and_date_conversion(self):
        raw = pd.DataFrame({"amount": ["3", "bad"], "date": ["2026-01-01", "bad"]})
        out, report = clean_data(raw, CleanOptions(numeric_columns=("amount",), date_columns=("date",)))
        self.assertEqual(report["conversion failures (set to missing)"], 2)
        self.assertEqual(out.amount.iloc[0], 3)
        self.assertTrue(pd.isna(out.date.iloc[1]))

    def test_drop_and_zero(self):
        raw = pd.DataFrame({"x": [1, None], "name": ["A", None]})
        dropped, _ = clean_data(raw, CleanOptions(missing="Drop rows", missing_columns=("x",)))
        self.assertEqual(len(dropped), 1)
        filled, _ = clean_data(raw, CleanOptions(missing="Zero (numeric only)", missing_columns=("x", "name")))
        self.assertEqual(filled.x.iloc[1], 0)
        self.assertTrue(pd.isna(filled.name.iloc[1]))

    def test_all_missing_column(self):
        raw = pd.DataFrame({"x": [None, None]})
        filled, _ = clean_data(raw, CleanOptions(missing="Median / mode", missing_columns=("x",),
                                                remove_duplicates=False))
        self.assertEqual(filled.x.isna().sum(), 2)

    def test_profiles(self):
        raw = pd.DataFrame({"x": [1, 1, None], "label": ["A", "A", "B"]})
        self.assertEqual(overview(raw)["duplicates"], 1)
        self.assertAlmostEqual(overview(raw)["completeness"], 500 / 6)
        self.assertEqual(profile(raw).missing.tolist(), [1, 0])
        self.assertEqual(numeric_summary(raw)["mean"].iloc[0], 1)

    def test_empty_profile(self):
        raw = pd.DataFrame({"x": pd.Series(dtype="float64")})
        self.assertIsNone(overview(raw)["completeness"])
        self.assertTrue(numeric_summary(raw).empty)

    def test_exports_neutralize_formulas(self):
        raw = pd.DataFrame({"=header": ["=1+1", "normal"], "n": [-1, 2]})
        self.assertIn("'=1+1", csv_bytes(raw).decode("utf-8-sig"))
        wb = load_workbook(BytesIO(excel_bytes(raw)))
        self.assertEqual(wb.sheetnames, ["Cleaned data", "Column profile", "Numeric summary"])
        self.assertEqual(wb["Cleaned data"]["A2"].data_type, "s")
        self.assertEqual(wb["Cleaned data"]["B2"].value, -1)
        self.assertTrue(wb["Column profile"]["A2"].value.startswith("'"))


if __name__ == "__main__":
    unittest.main()
