"""OpenDataKit's local-first Streamlit user interface."""
from pathlib import Path
import hashlib

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import streamlit as st

from opendatakit import __version__
from opendatakit.core import (
    CleanOptions, clean_data, csv_bytes, excel_bytes, load_data, numeric_summary,
    overview, profile, sheet_names,
)
from opendatakit.charts import make_chart
from opendatakit.analytics import FilterRule, filter_data, pivot_summary, correlation_summary
from opendatakit.ui import STYLE, BRAND, HEADER
from opendatakit.advanced_ui import regression_panel, pareto_panel, report_panel
from opendatakit.workspace_ui import profiling_panel, sql_panel, join_panel, forecast_panel
from opendatakit.insights_ui import outlier_panel, trend_panel, comparison_panel, style_chart, TEAL, BLUE

st.set_page_config(page_title="OpenDataKit", page_icon="📊", layout="wide", initial_sidebar_state="auto")
st.markdown(STYLE, unsafe_allow_html=True)
st.markdown(HEADER, unsafe_allow_html=True)

with st.sidebar:
    st.markdown(BRAND, unsafe_allow_html=True)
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
    st.caption(f"Version {__version__}")

try:
    raw = load_data(data, name, sheet=sheet, separator=separator, encoding=encoding)
except Exception as exc:
    st.error(f"Could not load dataset: {exc}")
    st.stop()

st.caption(f"Source: {name} · {len(raw):,} rows · {len(raw.columns)} columns")
overview_tab, clean_tab, filter_tab, chart_tab, workspace_tab, analysis_tab, export_tab = st.tabs(
    ["Overview", "Clean data", "Filter", "Visualize", "Data tools", "Advanced analytics", "Export"]
)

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

with filter_tab:
    st.subheader("Filter your dataset")
    st.caption("Combine filters to focus on specific records. Filters apply after cleaning, and update charts, analytics and exports.")
    original_cleaned = cleaned
    data_key = hashlib.sha256(data).hexdigest()[:12] + str(sheet)
    rules = []
    with st.container(border=True):
        selected = st.multiselect("Columns to filter", list(cleaned.columns), key=f"filter_columns_{data_key}")
        for column in selected:
            series = cleaned[column]
            numeric_filter = pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)
            a, b = st.columns([1, 2])
            operations = ["Between", "Missing", "Not missing"] if numeric_filter else ["Contains", "Equals", "Missing", "Not missing"]
            operation = a.selectbox(f"{column} · condition", operations, key=f"filter_op_{data_key}_{column}")
            value = None
            if operation == "Between":
                finite = series.replace([np.inf, -np.inf], np.nan).dropna()
                if finite.empty:
                    b.caption("No finite values to filter.")
                    continue
                lo, hi = float(finite.min()), float(finite.max())
                l, h = b.columns(2)
                lower = l.number_input(f"{column} · minimum", value=lo, key=f"filter_lo_{data_key}_{column}")
                upper = h.number_input(f"{column} · maximum", value=hi, key=f"filter_hi_{data_key}_{column}")
                value = (lower, upper)
            elif operation in {"Contains", "Equals"}:
                value = b.text_input(f"{column} · text", key=f"filter_text_{data_key}_{column}")
                if not value:
                    continue
            else:
                b.caption("Match missing or non-missing values.")
            rules.append(FilterRule(column, operation, value))
    try:
        cleaned = filter_data(original_cleaned, rules)
    except ValueError as exc:
        st.warning(f"{exc} No filters applied until the range is valid.")
        cleaned = original_cleaned
        rules = []
    a, b = st.columns(2)
    a.metric("Matching rows", f"{len(cleaned):,}")
    b.metric("Filtered out", f"{len(original_cleaned) - len(cleaned):,}")
    st.dataframe(cleaned.head(1000), hide_index=True, width="stretch")

with overview_tab:
    stats = overview(cleaned)
    st.subheader("Dataset overview")
    st.caption("All summaries reflect your cleaning options and active filters.")
    with st.container(key="overview_kpis"):
        a, b, c, d, e = st.columns(5)
        a.metric("Rows", f"{stats['rows']:,}")
        b.metric("Columns", stats["columns"])
        c.metric("Missing cells", f"{stats['missing']:,}")
        d.metric("Duplicate rows", f"{stats['duplicates']:,}")
        e.metric("Completeness", f"{stats['completeness']:.1f}%" if stats["completeness"] is not None else "N/A")
    if not cleaned.empty:
        left, right = st.columns([3, 2])
        with left.container(border=True):
            st.subheader("Missing values by column")
            missing = cleaned.isna().sum().sort_values(ascending=False).head(8)
            missing = missing[missing > 0].sort_values()
            if missing.empty:
                st.success("No missing values in the working dataset.")
            else:
                fig = go.Figure(go.Bar(x=missing.values, y=missing.index, orientation="h",
                                       marker_color="#DB7942", text=missing.values, textposition="auto"))
                fig.update_xaxes(title="Missing cells", rangemode="tozero", dtick=max(1, int(np.ceil(missing.max() / 5))))
                st.plotly_chart(style_chart(fig, 250), width="stretch")
        with right.container(border=True):
            st.subheader("Column types")
            types = cleaned.dtypes.astype(str).value_counts()
            fig = go.Figure(go.Pie(labels=types.index, values=types.values, hole=.57,
                                   marker_colors=[TEAL, BLUE, "#DB7942", "#8E5AB7", "#64748B"],
                                   textinfo="value"))
            st.plotly_chart(style_chart(fig, 250), width="stretch")
    with st.container(border=True):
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

with workspace_tab:
    profile_tab, sql_tab, join_tab = st.tabs(["Data profiling", "SQL workspace", "Dataset joins"])
    with profile_tab:
        profiling_panel(cleaned)
    with sql_tab:
        sql_panel(cleaned)
    with join_tab:
        join_panel(cleaned)

with analysis_tab:
    st.subheader("Advanced analytics")
    pivot_tab, correlation_tab, outlier_tab, trend_tab, compare_tab, regression_tab, pareto_tab, forecast_tab = st.tabs(
        ["Pivot table", "Correlation matrix", "Outliers", "Trends", "Compare groups", "Regression", "Pareto", "Forecasting"])
    with pivot_tab:
        st.caption("Group rows by a category and compare counts or numeric measures across dimensions.")
        if cleaned.empty:
            st.info("No rows to summarize. Adjust your filters or cleaning options.")
        else:
            columns = list(cleaned.columns)
            nums_for_pivot = list(cleaned.select_dtypes(include="number").columns)
            with st.container(border=True):
                a, b, c = st.columns(3)
                row_dim = a.selectbox("Pivot rows", columns, index=columns.index("region") if "region" in columns else 0)
                col_dim = b.selectbox("Pivot columns", [None] + [item for item in columns if item != row_dim],
                                      format_func=lambda value: "(None)" if value is None else value)
                measure_agg = c.selectbox("Pivot aggregation", ["Count"] + (["Sum", "Mean", "Median", "Min", "Max"] if nums_for_pivot else []))
                measure = st.selectbox("Pivot measure", nums_for_pivot) if measure_agg != "Count" else None
            try:
                pivot = pivot_summary(cleaned, row_dim, col_dim, measure, measure_agg)
                st.dataframe(pivot, hide_index=True, width="stretch")
                st.download_button("Download pivot CSV", csv_bytes(pivot), "pivot_summary.csv", "text/csv")
            except ValueError as exc:
                st.warning(str(exc))
    with correlation_tab:
        st.caption("Explore relationships among numeric variables. Correlation does not establish causation.")
        numeric_columns = list(cleaned.select_dtypes(include="number").columns)
        if len(numeric_columns) < 2 or cleaned.empty:
            st.info("At least two numeric columns and data rows are required.")
        else:
            with st.container(border=True):
                a, b = st.columns([3, 1])
                selected_numeric = a.multiselect("Numeric variables", numeric_columns, default=numeric_columns[:6], max_selections=15)
                method = b.selectbox("Correlation method", ["Pearson", "Spearman"])
            if len(selected_numeric) < 2:
                st.info("Select at least two numeric variables.")
            else:
                matrix, counts = correlation_summary(cleaned, selected_numeric, method.lower())
                fig = go.Figure(go.Heatmap(z=matrix.to_numpy(), x=matrix.columns, y=matrix.index,
                    zmin=-1, zmax=1, colorscale="RdBu", reversescale=True, zmid=0,
                    text=matrix.round(2).fillna("").astype(str).to_numpy(), texttemplate="%{text}",
                    customdata=counts.to_numpy(), hovertemplate="%{y} × %{x}<br>Correlation: %{z:.3f}<br>Pairwise observations: %{customdata}<extra></extra>",
                    colorbar={"title": "r"}))
                fig.update_layout(template="plotly_white", height=max(400, len(selected_numeric) * 39),
                                  margin=dict(l=20, r=20, t=12, b=45), yaxis={"autorange": "reversed"})
                st.plotly_chart(fig, width="stretch")
                st.caption("Blank cells indicate insufficient observations or a constant variable. At least 3 finite observations per pair are required.")
                axis_name = "variable"
                while axis_name in matrix.columns:
                    axis_name += " (row)"
                st.download_button("Download correlation CSV", csv_bytes(matrix.rename_axis(axis_name).reset_index()),
                                   "correlation_matrix.csv", "text/csv")
    with outlier_tab:
        outlier_panel(cleaned)
    with trend_tab:
        trend_panel(cleaned)
    with compare_tab:
        comparison_panel(cleaned)
    with regression_tab:
        regression_panel(cleaned)
    with pareto_tab:
        pareto_panel(cleaned)
    with forecast_tab:
        forecast_panel(cleaned)

with export_tab:
    st.subheader("Export your results")
    st.write(f"Export the current {len(cleaned):,}-row working dataset or its column-level summary.")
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
                                                       dedup, tuple(nums), tuple(dates), strategy, tuple(targets), tuple(rules))
        token = (data, name, sheet, separator, encoding, tuple(drop), trim, headers, dedup,
                 tuple(nums), tuple(dates), strategy, tuple(targets), tuple(rules))
        if st.session_state.get("workbook_token") == token:
            st.download_button("Download Excel", st.session_state["workbook_bytes"], "cleaned_data.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        else:
            st.session_state.pop("workbook_bytes", None)
            st.session_state.pop("workbook_token", None)
    st.caption("Excel includes cleaned data, column profiles and numeric statistics on separate sheets.")
    st.divider()
    st.subheader("Report builder")
    report_panel(cleaned, name)
