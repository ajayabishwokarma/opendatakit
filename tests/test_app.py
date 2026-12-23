import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest


class AppTests(unittest.TestCase):
    def test_sample_workflow(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Rows" and m.value == "22" for m in app.metric))
        next(c for c in app.checkbox if c.label == "Remove duplicate rows").uncheck().run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Rows" and m.value == "23" for m in app.metric))
        next(b for b in app.button if b.label == "Prepare Excel workbook").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state["workbook_bytes"].startswith(b"PK"))

    def test_filter_updates_dataset_and_export(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        next(w for w in app.multiselect if w.label == "Columns to filter").set_value(["region"]).run()
        self.assertFalse(app.exception)
        next(w for w in app.text_input if w.label == "region · text").set_value("West").run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Rows" and m.value == "6" for m in app.metric))
        next(w for w in app.button if w.label == "Prepare Excel workbook").click().run()
        self.assertFalse(app.exception)
        from io import BytesIO
        import pandas as pd
        data = pd.read_excel(BytesIO(app.session_state["workbook_bytes"]), sheet_name="Cleaned data")
        self.assertEqual(len(data), 6)
        self.assertTrue(data.region.eq("West").all())

    def test_advanced_analytics_controls(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        next(w for w in app.selectbox if w.label == "Pivot columns").set_value("product").run()
        next(w for w in app.selectbox if w.label == "Pivot aggregation").set_value("Sum").run()
        self.assertFalse(app.exception)
        next(w for w in app.selectbox if w.label == "Correlation method").set_value("Spearman").run()
        self.assertFalse(app.exception)

    def test_new_insights_panels(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        next(w for w in app.selectbox if w.label == "Detection method").set_value("Z-score").run()
        next(w for w in app.selectbox if w.label == "Trend group").set_value("region").run()
        next(w for w in app.selectbox if w.label == "Group B").set_value("West").run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Flagged observations" for m in app.metric))
        self.assertTrue(any(m.label == "Calendar periods" for m in app.metric))
        self.assertTrue(any(m.label == "Group B mean" for m in app.metric))

    def test_regression_pareto_report_controls(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        next(w for w in app.selectbox if w.label == "Predictor (X)").set_value("units").run()
        next(w for w in app.selectbox if w.label == "Contribution measure").set_value("revenue").run()
        next(w for w in app.multiselect if w.label == "Report sections").set_value(["Data quality", "Data preview"]).run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "R²" for m in app.metric))
        self.assertTrue(any(m.label == "Categories to reach 80%" for m in app.metric))
        self.assertTrue(any(m.label == "Selected sections" and m.value == "2" for m in app.metric))

    def test_upload_empty(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        next(r for r in app.radio if r.label == "Data source").set_value("Upload a file").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Upload a file to begin" in item.value for item in app.info))


if __name__ == "__main__":
    unittest.main()

class WorkspaceAppTests(unittest.TestCase):
    def test_new_tools(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        labels = [m.label for m in app.metric]
        self.assertIn("Columns with missing values", labels)
        self.assertIn("Holdout MAE", labels)
        next(b for b in app.button if b.label == "Run SQL query").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Query returned 22 rows" in m.value for m in app.success))
        next(b for b in app.button if b.label == "Join datasets").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any(m.label == "Joined rows" and m.value == "22" for m in app.metric))
        next(b for b in app.button if b.label == "Prepare PDF report").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Download PDF report" in str(e.proto) for e in app.get("download_button")))
