# Local verification

The initial release was tested on Python 3.12.16 with Streamlit 1.69.0,
Pandas 2.2.3, Plotly 6.9.0, openpyxl 3.1.5 and xlrd 2.0.1.

Command:

```bash
python -m unittest discover -s tests -v
```

Result: 18 tests passed.

Coverage includes CSV parsing, XLSX worksheet selection, input limits,
non-destructive cleaning, missing-value handling, type conversion,
statistics, formula-like text in exports, all six chart types and
Streamlit's sample workflow (including Excel download preparation).

Not verified: legacy XLS file parsing against a real XLS fixture, browser
visual rendering, high-volume performance, production hosting and formal
security auditing. The CI configuration is supplied but has not been run
on GitHub.
