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

    def test_upload_empty(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
        app.radio[0].set_value("Upload a file").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Upload a file to begin" in item.value for item in app.info))


if __name__ == "__main__":
    unittest.main()
