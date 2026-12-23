# OpenDataKit

[![Tests](https://github.com/ajayabishwokarma/opendatakit/actions/workflows/ci.yml/badge.svg)](https://github.com/ajayabishwokarma/opendatakit/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**A browser-based data analysis workspace for CSV and Excel.**

[Launch the live demo](https://opendatakit.streamlit.app/) · [Quick start](#quick-start) · [Roadmap](ROADMAP.md) · [Contribute](CONTRIBUTING.md) · [Report an issue](https://github.com/ajayabishwokarma/opendatakit/issues/new/choose)

OpenDataKit is an open-source, no-code toolkit for inspecting, cleaning and visualizing CSV and Excel datasets. It is built for students, analysts and small teams who want to explore tabular data without writing a Python script.

**Project status:** Current version (0.5.0). The bundled sales dataset is fictional. No usage, download or contributor statistics are claimed.

## Features

| Feature | Description |
| --- | --- |
| Import | CSV with configurable delimiter and encoding; Excel XLSX and XLS with worksheet selection |
| Clean | Trim text, normalize headers, remove columns and duplicates, convert numeric/date fields, handle missing values |
| Filter | Multi-column filters with numeric ranges, text matching and missing-value conditions |
| Advanced analytics | Pivot tables with configurable row/column dimensions and six aggregations; Pearson and Spearman correlation heatmaps |
| Insight tools | IQR / Z-score outlier detection, grouped calendar trend analysis, two-group numeric comparison |
| Modeling | Simple linear regression with fitted line, R², RMSE and residual diagnostics; Pareto contribution analysis with cumulative percentages |
| Reports | Customizable, printable HTML and paginated PDF reports (raw-row preview optional) |
| Data profiling | Detailed quality flags, uniqueness, infinite-value counts, selected distributions, CSV and standalone HTML profile reports |
| SQL workspace | Read-only SQLite SELECT queries, aggregates and nonrecursive CTEs on the working dataset; CSV results |
| Dataset joins | Join a second CSV/Excel file with key mapping and left, inner, right or outer joins; preview and CSV result |
| Forecasting | Calendar aggregation, linear trend and last-observation forecasts with chronological holdout MAE and baseline |
| Inspect | Row and column counts, completeness, column types, missing counts, unique values and descriptive statistics |
| Visualize | Interactive bar, line, scatter, histogram, box and donut charts with Plotly |
| Export | Cleaned CSV, column profile CSV, multi-sheet Excel workbook, interactive HTML chart, pivot, correlation, flagged-row, trend, group-comparison, regression and Pareto CSVs; standalone HTML and PDF reports, forecast, SQL, join and profiling CSVs |
| Try it out | Built-in fictional sales sample, including missing values and a duplicate |

## Quick start

Install Python 3.11 or 3.12, clone this repository and open a terminal in its root directory.

```bash
git clone https://github.com/ajayabishwokarma/opendatakit.git
cd opendatakit
```

```bash
python -m venv .venv
```

Activate the environment:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows Command Prompt: `.venv\Scripts\activate.bat`
- macOS/Linux: `source .venv/bin/activate`

Then install dependencies and run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

## Usage

1. Select **Sample sales data** or **Upload a file** in the sidebar.
2. Use **Clean data** to choose transformations. Review the operation counts and the cleaned preview. The original file remains unchanged.
3. Open **Filter** to combine numeric ranges, case-insensitive text matching or missing-value conditions. The original upload is unchanged.
4. Open **Overview** for the current working dataset's quality metrics and descriptive statistics.
5. Use **Visualize** to choose a chart type and axes. For example, with the sample, select Bar, group by region, choose Sum and choose revenue.
6. Use **Advanced analytics** to build pivot tables, correlation matrices, outlier reports, calendar trends, category comparisons, regression models, Pareto analyses or time-series forecasts. Download each result as CSV.
7. Open **Export** to download CSV or prepare an Excel workbook containing the cleaned data, column profile and numeric summary. Download the interactive chart from the Visualize tab. Use the **Report builder** in Export to generate a shareable HTML or PDF report.

### Try the new tools with sample data

- **Data tools → Data profiling:** inspect missing values and uniqueness, choose a distribution, then export the HTML profile.
- **Data tools → SQL workspace:** run the query below and download the result.
- **Data tools → Dataset joins:** choose the sample product lookup, select product on both sides, and run a left join. Download the result and re-upload it to analyze the combined table.
- **Advanced analytics → Forecasting:** select date and revenue, monthly sum, a three-period horizon and either forecasting method; compare holdout MAE with the naive baseline.
- **Export → Report builder:** choose report sections, prepare a PDF and download it. Raw rows are excluded unless explicitly selected.

```sql
SELECT region, SUM(revenue) AS total_revenue
FROM dataset
GROUP BY region
ORDER BY total_revenue DESC;
```

## Cleaning behavior and limits

- The initial working view trims strings and removes exact duplicate rows; both options can be disabled.
- Columns are first imported with unique, trimmed names. Optional normalization converts names to snake_case and resolves collisions.
- Numeric and date conversions coerce unparseable values to missing and report the number of failures. Review ambiguous dates and inferred numeric identifiers (e.g., leading-zero IDs) carefully; imports use Pandas' type inference.
- Missing-value strategies act only on the selected columns: keep, drop rows, numeric median/non-numeric mode, or fill numeric columns with zero. Entirely missing columns cannot be median/mode-imputed and are left missing.
- Completeness is the fraction of non-missing cells; zero-cell datasets display N/A.
- Exports prefix formula-like text with an apostrophe, including headers, to reduce spreadsheet formula injection risk. This intentionally changes those exported text values. Check exports before using them in downstream automation.
- Inputs are limited to 20 MiB, 100,000 rows, 200 columns and 2 million cells. XLSX archives expanding beyond 150 MiB are rejected. These are application limits, not a guarantee of protection against hostile files or memory exhaustion.
- Filters are combined with AND and applied after cleaning. Charts, summaries and exports use the resulting working dataset.
- Pivot tables support up to 100 row categories and 30 column categories. Missing measures remain missing when aggregating sums.
- Correlations use finite pairwise observations, require at least 3 observations per pair, and support up to 15 numeric variables. Correlation is not evidence of causation.
- Outlier detection supports IQR and population-standard-deviation Z-score thresholds. It flags records for review without removing them; missing and infinite values are excluded.
- Trend analysis supports daily through yearly UTC calendar grouping, up to 500 observed periods and 12 category groups. Invalid dates are counted and excluded.
- Category comparisons require two distinct nonmissing categories. The tool compares finite numeric values, and computes percentage change relative to the absolute Group A value (undefined when zero).
- Regression is exploratory ordinary least squares with one predictor, at least three finite pairs and nonconstant numeric variables. Its fit metrics are in-sample, not a validation or causal estimate.
- Pareto analysis ranks up to 100 categories by row counts or sums of nonnegative finite measures; charts show up to 25 categories but cumulative shares use the full included distribution.
- HTML reports contain only selected sections; raw-row previews are optional and capped at 50 rows. Review column names, statistics and previews before sharing.
- The SQL workspace uses a fresh private in-memory SQLite database for each query; only read operations on the dataset and an allowlist of functions are permitted. There is a three-second SQL execution budget (excluding import), a 5,000-row maximum, 100,000 result cells and 10 MB of result values. SQLite type conversions may differ from Pandas.
- Joins require nonmissing compatible key columns, with unique keys on at least one side. Many-to-many joins are intentionally blocked; result size limits match imports. Results are separate from the active dataset.
- Forecasting requires six or more consecutive observed periods with finite aggregates, permits up to 24 future periods, and provides a chronological holdout MAE against a last-observation baseline. These simple models do not account for seasonality or uncertainty, and negative projections may occur.
- PDF is generated in memory; the preview is limited to 50 rows and the first 20 columns, long fields are shortened, and characters outside the PDF fonts are replaced. HTML retains Unicode and all preview columns.
- Aggregated charts show the highest 25 categories; pie proportions refer to those displayed categories. Other charts sample up to 5,000 non-missing rows.
- Excel formulas are not calculated by the application; results depend on cached values stored in the workbook. Excel formatting is not preserved. XLS support is for legacy spreadsheets.
- This is an exploratory data tool, not a substitute for domain-specific data validation.

## Privacy

No account, external AI API or database is required. The application does not intentionally persist uploaded datasets to disk or send them to third-party analytics services. Uploaded data and generated downloads are handled by the Streamlit server; if the app is hosted remotely, files are processed on that remote host. Run locally for confidential data and only upload files you are authorized to process. The app is not an authenticated multi-tenant service.

## Project layout

```text
OpenDataKit/
├── app.py                    # Streamlit interface
├── opendatakit/
│   ├── core.py               # Import, cleaning, profiling and exports
│   ├── charts.py             # Plotly chart builder
│   ├── analytics.py          # Filtering, pivot tables and correlations
│   ├── ui.py                 # Dashboard styling
│   ├── insights.py           # Outlier, trend and comparison calculations
│   ├── insights_ui.py        # Advanced insight panels
│   ├── advanced.py           # Regression, Pareto and report generation
│   ├── advanced_ui.py        # Modeling and report panels
│   ├── workspace.py          # Profiling, SQL, join and forecasting logic
│   ├── workspace_ui.py       # Data tools and forecast panels
│   ├── pdf_report.py         # Paginated PDF report generation
│   └── __init__.py
├── data/                     # Fictional sales and product lookup demos
├── tests/                    # Unit and Streamlit smoke tests
├── .streamlit/config.toml    # Theme, upload limit, telemetry setting
├── .github/workflows/ci.yml  # Automated tests
├── requirements.txt
├── ROADMAP.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── README.md
```

## Tests

From the project root with dependencies installed:

```bash
python -m unittest discover -s tests -v
```

The test suite covers import, cleaning, statistics, exports, charts, advanced analytics, filtered export and the Streamlit sample workflow. GitHub Actions is configured to run tests with Python 3.11 and 3.12 after pushing to GitHub.

## Deployment

To share the app, push the source files to a public GitHub repository and deploy the project through a Python hosting service that supports Streamlit. Set the entry point to `app.py` and install `requirements.txt`. No API keys are needed. Hosted demo: https://opendatakit.streamlit.app/

See [PUBLISHING.md](PUBLISHING.md) for step-by-step GitHub instructions.

## Contributing

Bug reports, documentation improvements, accessibility feedback and new tests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), browse the [roadmap](ROADMAP.md), or open an [issue](https://github.com/ajayabishwokarma/opendatakit/issues/new/choose). Please use synthetic or anonymized datasets when reporting issues.

## License

Distributed under the [MIT License](LICENSE).
