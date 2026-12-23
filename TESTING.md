# Local verification

Version 0.5.0 was tested using Python 3.12.16, Streamlit 1.69.0,
Pandas 2.2.3 and ReportLab 4.4.10.

Run:

```bash
python -m unittest discover -s tests -v
```

The suite covers imports, cleaning, statistics, exports, chart generation, combined filters,
pivots, correlations, outliers, trends, comparisons, regression, Pareto, HTML reports,
detailed profiling, SQLite aggregates and query restrictions, join validation,
chronological forecasting, PDF generation, and Streamlit UI workflows.
A sample PDF was also opened with a PDF parser to verify pagination, text, and default exclusion of raw-row previews.

Limitations: not a formal security audit; legacy XLS fixtures, large-file performance and
comprehensive cross-device visual testing remain follow-up work. CI runs Python 3.11 and 3.12.
