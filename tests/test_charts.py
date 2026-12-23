import unittest
import pandas as pd
from opendatakit.charts import make_chart


class ChartTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame({"region": ["A", "A", "B"], "sales": [3, 4, 5], "day": [1, 2, 3]})

    def test_bar_aggregation(self):
        fig = make_chart(self.data, "Bar", "region", "sales", "Sum")
        self.assertEqual(list(fig.data[0].y), [7, 5])

    def test_count(self):
        fig = make_chart(self.data, "Bar", "region", aggregation="Count")
        self.assertEqual(list(fig.data[0].y), [2, 1])

    def test_all_other_chart_types(self):
        for kind, x, y in [("Pie", "region", "sales"), ("Line", "day", "sales"),
                           ("Scatter", "day", "sales"), ("Histogram", "sales", None), ("Box", "sales", None)]:
            with self.subTest(kind=kind):
                self.assertTrue(make_chart(self.data, kind, x, y).data)

    def test_pie_rejects_negative(self):
        data = pd.DataFrame({"a": ["A", "B"], "b": [-1, 2]})
        with self.assertRaises(ValueError):
            make_chart(data, "Pie", "a", "b")


if __name__ == "__main__":
    unittest.main()
