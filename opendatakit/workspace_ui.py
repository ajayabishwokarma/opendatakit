"""Interactive profiling, SQL, join and forecasting workspaces."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from opendatakit.core import csv_bytes, load_data, overview, sheet_names
from opendatakit.insights_ui import style_chart, TEAL, ORANGE
from opendatakit.workspace import deep_profile, sql_query, join_datasets, forecast_series


def profiling_panel(frame):
    st.subheader("Automated data profiling")
    st.caption("Review missing values, uniqueness, constant columns and infinite numeric values. Flags are diagnostic, not proof of data errors.")
    if frame.empty:
        st.info("No working rows to profile.")
        return
    result = deep_profile(frame)
    a, b, c = st.columns(3)
    a.metric("Columns with missing values", int(result.missing.gt(0).sum()))
    b.metric("Constant columns", int(result.unique.eq(1).sum()))
    c.metric("Infinite cells", int(result.infinite.sum()))
    st.dataframe(result, hide_index=True, width="stretch")
    column = st.selectbox("Inspect distribution", list(frame.columns))
    series = frame[column]
    if pd.api.types.is_numeric_dtype(series):
        valid = series.replace([float("inf"), -float("inf")], float("nan")).dropna()
        if len(valid):
            fig = go.Figure(go.Histogram(x=valid.sample(min(len(valid), 5000), random_state=42), marker_color=TEAL))
            fig.update_xaxes(title=column)
            st.plotly_chart(style_chart(fig, 320), width="stretch")
            st.caption("Histogram uses a repeatable sample of at most 5,000 finite values.")
    else:
        counts = series.dropna().astype(str).value_counts().head(15).sort_values()
        if len(counts):
            fig = go.Figure(go.Bar(x=counts.values, y=counts.index, orientation="h", marker_color=TEAL))
            st.plotly_chart(style_chart(fig, 320), width="stretch")
            st.caption("Top 15 nonmissing values by frequency.")
    st.download_button("Download detailed profile CSV", csv_bytes(result), "detailed_profile.csv", "text/csv")
    stats = overview(frame)
    html = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>OpenDataKit data profile</title><style>body{font:15px system-ui;margin:24px;color:#173448}div{overflow:auto}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:left}th{background:#e1f4f0}</style></head><body><h1>Data profiling report</h1>'
    html += f"<p>{stats['rows']:,} working rows · {stats['columns']} columns · {stats['missing']:,} missing cells · {stats['duplicates']:,} duplicates</p>"
    html += "<div>" + result.to_html(index=False, escape=True, border=0) + "</div></body></html>"
    st.download_button("Download profiling report (HTML)", html, "data_profile.html", "text/html")


def sql_panel(frame):
    st.subheader("SQL query workspace")
    st.caption("Run read-only SQLite SELECT queries on the current cleaned and filtered table named dataset. Results are separate from your working data.")
    st.code("SELECT * FROM dataset LIMIT 100;", language="sql")
    with st.expander("Table schema and example"):
        st.dataframe(pd.DataFrame({"Column": frame.columns, "Pandas type": frame.dtypes.astype(str).values}), hide_index=True)
        st.code('SELECT COUNT(*) AS row_count FROM dataset;', language="sql")
        st.caption('Use double quotes around column names containing spaces. Nonrecursive CTEs and common aggregate/window functions are available; writes and external databases are blocked.')
    with st.form("sql_form"):
        query = st.text_area("SQL query", "SELECT * FROM dataset LIMIT 100;", height=135, max_chars=20000)
        limit = st.selectbox("Maximum query rows", [100, 500, 1000, 5000], index=2)
        run = st.form_submit_button("Run SQL query", type="primary")
    if run:
        try:
            result, truncated = sql_query(frame, query, limit)
            st.success(f"Query returned {len(result):,} rows.")
            if truncated:
                st.warning("Result capped by the row, cell or byte limit. Add filters or LIMIT to narrow it.")
            st.dataframe(result, hide_index=True, width="stretch")
            st.download_button("Download SQL result CSV", csv_bytes(result), "query_result.csv", "text/csv", on_click="ignore")
        except ValueError as exc:
            st.warning(str(exc))


def join_panel(frame):
    st.subheader("Dataset joins")
    st.caption("Combine the current cleaned and filtered dataset (left) with a second file (right). Preview and export the result without changing the original data.")
    source = st.radio("Right dataset source", ["Sample product lookup", "Upload second dataset"], horizontal=True)
    if source == "Sample product lookup":
        name = "sample_products.csv"
        data = (Path(__file__).resolve().parents[1] / "data" / name).read_bytes()
        sheet, sep, encoding = 0, ",", "utf-8-sig"
    else:
        upload = st.file_uploader("Second CSV or Excel file", type=["csv", "xlsx", "xls"], key="join_upload")
        if upload is None:
            return
        name, data = upload.name, upload.getvalue()
        sheet, sep, encoding = 0, ",", "utf-8-sig"
        try:
            if name.lower().endswith(".csv"):
                sep = st.selectbox("Second CSV delimiter", [",", ";", "\t", "|"])
                encoding = st.selectbox("Second CSV encoding", ["utf-8-sig", "latin-1", "utf-16"])
            else:
                sheet = st.selectbox("Second worksheet", sheet_names(data, name))
        except Exception as exc:
            st.warning(f"Could not read second workbook: {exc}")
            return
    try:
        right = load_data(data, name, sheet=sheet, separator=sep, encoding=encoding)
    except Exception as exc:
        st.warning(f"Could not load second dataset: {exc}")
        return
    st.caption(f"Right table: {name} · {len(right):,} rows")
    with st.expander("Preview right table"):
        st.dataframe(right.head(20), hide_index=True, width="stretch")
    common = [c for c in frame.columns if c in right.columns]
    a, b = st.columns(2)
    lkey = a.multiselect("Left join keys", list(frame.columns), default=common[:1])
    rkey = b.multiselect("Right join keys (matching order)", list(right.columns), default=common[:1])
    how = st.selectbox("Join type", ["left", "inner", "right", "outer"], format_func=lambda x: x.title())
    st.caption("Keys must be nonmissing, compatible types and unique on at least one side. Many-to-many joins are not supported.")
    if st.button("Join datasets", type="primary"):
        try:
            result, relationship = join_datasets(frame, right, lkey, rkey, how)
            a, b, c = st.columns(3)
            a.metric("Joined rows", len(result))
            b.metric("Joined columns", len(result.columns))
            c.metric("Key relationship", relationship.replace("_", " "))
            st.dataframe(result.head(1000), hide_index=True, width="stretch")
            st.download_button("Download joined CSV", csv_bytes(result), "joined_dataset.csv", "text/csv", on_click="ignore")
            st.caption("To analyze the joined dataset, download it and re-upload it from the sidebar.")
        except ValueError as exc:
            st.warning(str(exc))


def forecast_panel(frame):
    st.caption("Explore simple time-series extrapolations and compare chronological holdout error with a last-observation baseline. Not a prediction guarantee.")
    dates = [c for c in frame.columns if not pd.api.types.is_numeric_dtype(frame[c])]
    numeric = list(frame.select_dtypes(include="number").columns)
    if not dates or frame.empty:
        st.info("A date column and working rows are required.")
        return
    with st.container(border=True):
        a, b = st.columns(2)
        date = a.selectbox("Forecast date", dates, index=dates.index("date") if "date" in dates else 0)
        agg = b.selectbox("Forecast aggregation", ["Sum", "Mean", "Count"] if numeric else ["Count"])
        measure = a.selectbox("Forecast measure", numeric, index=numeric.index("revenue") if "revenue" in numeric else 0) if agg != "Count" else None
        freq = b.selectbox("Forecast frequency", ["Monthly", "Weekly", "Daily", "Quarterly", "Yearly"])
        method = a.selectbox("Forecast method", ["Linear trend", "Last observation"])
        horizon = b.slider("Forecast horizon (periods)", 1, 24, 3)
    try:
        fit = forecast_series(frame, date, measure, freq, agg, method, horizon)
    except (ValueError, OverflowError) as exc:
        st.info(str(exc))
        return
    a, b, c = st.columns(3)
    a.metric("Holdout MAE", f"{fit.mae:,.3g}")
    b.metric("Naive baseline MAE", f"{fit.baseline_mae:,.3g}")
    c.metric("Holdout periods", fit.test_periods)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fit.history.Period, y=fit.history.Value, mode="lines+markers", name="Observed", line_color=TEAL))
    future = pd.concat([fit.history.tail(1).rename(columns={"Value": "Forecast"}), fit.forecast])
    fig.add_trace(go.Scatter(x=future.Period, y=future.Forecast, mode="lines+markers", name="Forecast", line=dict(color=ORANGE, dash="dash")))
    fig.update_yaxes(title=agg if measure is None else f"{agg} of {measure}")
    st.plotly_chart(style_chart(fig, 360), width="stretch")
    st.caption(f"Excluded {fit.excluded_dates} invalid-date rows. Models use consecutive observed calendar periods. Holdout is the last 20% (at least one period); future values use all history. No seasonality or uncertainty intervals are modeled.")
    st.dataframe(fit.forecast, hide_index=True, width="stretch")
    st.download_button("Download forecast CSV", csv_bytes(fit.forecast), "forecast.csv", "text/csv")
