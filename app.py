"""OpenDataKit's local-first Streamlit user interface."""
from pathlib import Path

import streamlit as st

from opendatakit.core import (
    CleanOptions, clean_data, csv_bytes, excel_bytes, load_data, numeric_summary,
    overview, profile, sheet_names,
)
from opendatakit.charts import make_chart

st.set_page_config(page_title="OpenDataKit", page_icon="📊", layout="wide")
st.title("OpenDataKit")
st.caption("Upload, clean, explore and export tabular data — without writing code.")

with st.sidebar:
    st.header("Dataset")
    source = st.radio("Data source", ["Sample sales data", "Upload a file"])
    sheet, separator, encoding = 0, ",", "utf-8-sig"
    if source == "Sample sales data":
        name = "sample_sales.csv"
        data = (Path(__file__).parent / "data" / name).read_bytes()
        st.caption("Fictional sales records for demonstration.")
    else:
        upload = st.file_uploader("CSV or Excel", type=["csv", "xlsx", "xls"])
        if upload is None:
            st.info("Upload a file to begin, or choose the sample dataset.")
            st.stop()
        name, data = upload.name, upload.getvalue()
        if name.lower().endswith(".csv"):
            separator = st.selectbox("CSV delimiter", [",", ";", "\t", "|"],
                                     format_func=lambda x: {",": "Comma", ";": "Semicolon", "\t": "Tab", "|": "Pipe"}[x])
            encoding = st.selectbox("CSV encoding", ["utf-8-sig", "latin-1", "utf-16"])
        else:
            try:
                sheet = st.selectbox("Worksheet", sheet_names(data, name))
            except Exception as exc:
                st.error(f"Could not read workbook: {exc}")
                st.stop()
    st.divider()
    st.caption("Files are processed by the server running this app. For confidential files, run locally. No external analytics service is used.")

try:
    raw = load_data(data, name, sheet=sheet, separator=separator, encoding=encoding)
except Exception as exc:
    st.error(f"Could not load dataset: {exc}")
    st.stop()

st.caption(f"Source: {name} · {len(raw):,} rows · {len(raw.columns)} columns")
overview_tab, clean_tab, chart_tab, export_tab = st.tabs(["Overview", "Clean data", "Visualize", "Export"])

with clean_tab:
    st.subheader("Cleaning options")
    st.caption("Changes update the working dataset immediately. Your original upload remains unchanged.")
    left, right = st.columns(2)
    with left:
        drop = st.multiselect("Remove columns", list(raw.columns))
        remaining = [col for col in raw.columns if col not in drop]
        trim = st.checkbox("Trim text and treat blank strings as missing", True)
        headers = st.checkbox("Normalize column names to snake_case")
        dedup = st.checkbox("Remove duplicate rows", True)
    with right:
        nums = st.multiselect("Convert columns to numbers", remaining)
        dates = st.multiselect("Convert columns to dates", [c for c in remaining if c not in nums])
        strategy = st.selectbox("Missing-value strategy", ["Keep", "Drop rows", "Median / mode", "Zero (numeric only)"])
        targets = st.multiselect("Apply missing-value strategy to", remaining, default=remaining,
                                 disabled=strategy == "Keep")
    try:
        cleaned, report = clean_data(raw, CleanOptions(
            drop_columns=tuple(drop), trim_text=trim, normalize_headers=headers,
            remove_duplicates=dedup, numeric_columns=tuple(nums), date_columns=tuple(dates),
            missing=strategy, missing_columns=tuple(targets),
        ))
    except (ValueError, TypeError, KeyError) as exc:
        st.error(f"Adjust cleaning options: {exc}")
        st.stop()
    st.subheader("Cleaning results")
    a, b, c = st.columns(3)
    a.metric("Rows remaining", f"{len(cleaned):,}", f"{len(cleaned) - len(raw):,}")
    b.metric("Missing cells", f"{overview(cleaned)['missing']:,}", delta_color="inverse",
             delta=f"{overview(cleaned)['missing'] - overview(raw)['missing']:,}")
    c.metric("Duplicates removed", report["duplicate rows removed"])
    st.dataframe([{"Operation": key.capitalize(), "Affected": value} for key, value in report.items()],
                 hide_index=True, width="stretch")
    if report["conversion failures (set to missing)"]:
        st.warning("Values that could not be converted were set to missing. Review the preview before exporting.")
    st.subheader("Cleaned preview")
    st.dataframe(cleaned.head(1000), width="stretch", hide_index=True)

with overview_tab:
    stats = overview(cleaned)
    st.subheader("Dataset overview")
    st.caption("All summaries reflect the current cleaning options.")
    a, b, c, d, e = st.columns(5)
    a.metric("Rows", f"{stats['rows']:,}")
    b.metric("Columns", stats["columns"])
    c.metric("Missing cells", f"{stats['missing']:,}")
    d.metric("Duplicate rows", f"{stats['duplicates']:,}")
    e.metric("Completeness", f"{stats['completeness']:.1f}%" if stats["completeness"] is not None else "N/A")
    st.subheader("Column profile")
    st.dataframe(profile(cleaned), hide_index=True, width="stretch")
    st.subheader("Numeric statistics")
    summary = numeric_summary(cleaned)
    if summary.empty:
        st.info("No numeric values available. Convert suitable columns in Clean data.")
    else:
        st.dataframe(summary, hide_index=True, width="stretch")
    st.subheader("Data preview")
    n = st.select_slider("Preview rows", options=[10, 25, 50, 100, 500, 1000], value=25)
    st.dataframe(cleaned.head(n), hide_index=True, width="stretch")

with chart_tab:
    st.subheader("Chart builder")
    if cleaned.empty:
        st.info("No rows to visualize. Adjust cleaning options.")
    else:
        columns = list(cleaned.columns)
        numeric = list(cleaned.select_dtypes(include="number").columns)
        kind = st.selectbox("Chart type", ["Bar", "Line", "Scatter", "Histogram", "Box", "Pie"])
        x, y, agg = None, None, "Count"
        a, b = st.columns(2)
        if kind in {"Bar", "Pie"}:
            x = a.selectbox("Group by", columns, index=columns.index("region") if "region" in columns else 0)
            agg = b.selectbox("Aggregation", ["Count"] + (["Sum", "Mean", "Median"] if numeric else []))
            if agg != "Count":
                y = st.selectbox("Numeric measure", numeric)
            st.caption("Displays at most 25 categories, ordered by the selected aggregation. Pie shares are relative to shown categories.")
        elif not numeric:
            st.info("This chart needs a numeric column. Convert a column in Clean data.")
        elif kind in {"Histogram", "Box"}:
            x = a.selectbox("Numeric column", numeric)
            st.caption("Charts use up to 5,000 non-missing rows (a repeatable sample if larger).")
        else:
            x = a.selectbox("X axis", columns)
            y = b.selectbox("Y axis", numeric)
            st.caption("Charts use up to 5,000 non-missing rows (a repeatable sample if larger). Lines sort by X.")
        if x is not None:
            try:
                fig = make_chart(cleaned, kind, x, y, agg)
                st.plotly_chart(fig, width="stretch")
                st.download_button("Download interactive chart (HTML)", fig.to_html(include_plotlyjs=True),
                                   "chart.html", "text/html")
            except (ValueError, TypeError) as exc:
                st.warning(str(exc))

with export_tab:
    st.subheader("Export your results")
    st.write(f"Export the current {len(cleaned):,}-row dataset or its column-level summary.")
    st.caption("For spreadsheet safety, exported text that begins with a formula-like character is prefixed with an apostrophe.")
    a, b, c = st.columns(3)
    a.download_button("Download CSV", csv_bytes(cleaned), "cleaned_data.csv", "text/csv")
    b.download_button("Download profile CSV", csv_bytes(profile(cleaned)), "column_profile.csv", "text/csv")
    with c:
        if st.button("Prepare Excel workbook"):
            with st.spinner("Preparing workbook..."):
                st.session_state["workbook_bytes"] = excel_bytes(cleaned)
                # Tie the prepared bytes to the current data and options.
                st.session_state["workbook_token"] = (data, name, sheet, separator, encoding, tuple(drop), trim, headers,
                                                       dedup, tuple(nums), tuple(dates), strategy, tuple(targets))
        token = (data, name, sheet, separator, encoding, tuple(drop), trim, headers, dedup,
                 tuple(nums), tuple(dates), strategy, tuple(targets))
        if st.session_state.get("workbook_token") == token:
            st.download_button("Download Excel", st.session_state["workbook_bytes"], "cleaned_data.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        else:
            st.session_state.pop("workbook_bytes", None)
            st.session_state.pop("workbook_token", None)
    st.caption("Excel includes cleaned data, column profiles and numeric statistics on separate sheets.")
