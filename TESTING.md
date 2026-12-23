# Local verification

Version 0.4.0 was tested on Python 3.12.16 with Streamlit 1.69.0,
Pandas 2.2.3, Plotly 6.9.0, openpyxl 3.1.5 and xlrd 2.0.1.

Command:

```bash
python -m unittest discover -s tests -v
```

Result: 45 tests passed.

Coverage includes CSV parsing, XLSX worksheet selection, input limits,
non-destructive cleaning, missing-value handling, type conversion,
statistics, formula-like text in exports, all six chart types, combined filters, filtered workbook export, pivot tables,
correlations, outlier counts, calendar aggregation, group comparisons, regression, Pareto, HTML escaping, report privacy controls and Streamlit's sample workflow (including Excel download preparation).

Not verified: legacy XLS file parsing against a real XLS fixture, exhaustive browser
visual rendering across devices, high-volume performance, production-scale hosting and formal
security auditing. The previous release passed GitHub Actions; this release should be verified in CI after publishing.
