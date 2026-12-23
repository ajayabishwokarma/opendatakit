"""Additional analysis and report panels."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from opendatakit.advanced import linear_regression, pareto_summary, build_report, REPORT_SECTIONS
from opendatakit.core import csv_bytes, overview
from opendatakit.pdf_report import pdf_report
from opendatakit.insights_ui import style_chart, TEAL, BLUE, ORANGE


def regression_panel(frame):
    st.caption("Fit a simple linear model and inspect prediction errors. This is an in-sample exploratory fit, not a causal or forecasting claim.")
    numeric = list(frame.select_dtypes(include="number").columns)
    if len(numeric) < 2 or frame.empty:
        st.info("At least two numeric columns are required.")
        return
    with st.container(border=True):
        a, b = st.columns(2)
        x = a.selectbox("Predictor (X)", numeric, index=numeric.index("units") if "units" in numeric else 0)
        choices = [c for c in numeric if c != x]
        y = b.selectbox("Response (Y)", choices, index=choices.index("revenue") if "revenue" in choices else 0)
    try:
        fit = linear_regression(frame, x, y)
    except ValueError as exc:
        st.info(str(exc))
        return
    a, b, c, d = st.columns(4)
    a.metric("R²", f"{fit.r_squared:.3f}")
    b.metric("RMSE", f"{fit.rmse:,.3g}")
    c.metric("Slope", f"{fit.slope:,.3g}")
    d.metric("Finite pairs", f"{len(fit.rows):,}")
    sample = fit.rows.sample(min(len(fit.rows), 5000), random_state=42)
    endpoints = fit.rows.sort_values("Predictor").iloc[[0, -1]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=sample.Predictor, y=sample.Actual, mode="markers", name="Observed",
                            marker=dict(color=TEAL, opacity=.65, size=7)))
    fig.add_trace(go.Scatter(x=endpoints.Predictor, y=endpoints.Predicted, mode="lines", name="Fitted line",
                            line=dict(color=ORANGE, width=3)))
    fig.update_xaxes(title=x); fig.update_yaxes(title=y)
    st.plotly_chart(style_chart(fig, 365), width="stretch")
    st.caption(f"Fitted equation: Y = {fit.intercept:,.4g} + ({fit.slope:,.4g} × X). Fit uses all finite pairs; chart samples up to 5,000 observations.")
    with st.expander("Residual diagnostics"):
        residuals = go.Figure(go.Scatter(x=sample.Predicted, y=sample.Residual, mode="markers",
                                        marker=dict(color=BLUE, opacity=.65)))
        residuals.add_hline(y=0, line_dash="dash", line_color=ORANGE)
        residuals.update_xaxes(title="Predicted"); residuals.update_yaxes(title="Residual")
        st.plotly_chart(style_chart(residuals, 280), width="stretch")
        st.dataframe(fit.rows.head(100), width="stretch", hide_index=True)
    exported = fit.rows.assign(**{"Predictor column": x, "Response column": y})
    st.download_button("Download fitted results CSV", csv_bytes(exported), "regression_results.csv", "text/csv")


def pareto_panel(frame):
    st.caption("Rank categories to find the contributors responsible for most of a total.")
    if frame.empty:
        st.info("No working rows to analyze.")
        return
    categories = [c for c in frame.columns if frame[c].nunique(dropna=False) <= 100]
    numeric = list(frame.select_dtypes(include="number").columns)
    if not categories:
        st.info("Select data with a category containing at most 100 distinct values.")
        return
    with st.container(border=True):
        a, b = st.columns(2)
        category = a.selectbox("Pareto category", categories, index=categories.index("product") if "product" in categories else 0)
        measure = b.selectbox("Contribution measure", [None] + numeric, format_func=lambda x: "Row count" if x is None else f"Sum of {x}")
    try:
        result = pareto_summary(frame, category, measure)
    except ValueError as exc:
        st.info(str(exc))
        return
    threshold = int(np.searchsorted(result["Cumulative (%)"].to_numpy(), 80, side="left")) + 1
    a, b, c = st.columns(3)
    a.metric("Total contribution", f"{result.Value.sum():,.4g}")
    b.metric("Categories to reach 80%", threshold)
    c.metric("Leading category share", f"{result['Share (%)'].iloc[0]:.1f}%")
    plot = result.head(25)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=plot.Category, y=plot.Value, name="Contribution", marker_color=TEAL), secondary_y=False)
    fig.add_trace(go.Scatter(x=plot.Category, y=plot["Cumulative (%)"], mode="lines+markers",
                             name="Cumulative share", line=dict(color=ORANGE, width=3)), secondary_y=True)
    fig.add_hline(y=80, line_dash="dash", line_color=BLUE, secondary_y=True)
    fig.update_yaxes(title_text="Contribution", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative %", range=[0, 105], secondary_y=True)
    fig.update_xaxes(automargin=True)
    st.plotly_chart(style_chart(fig, 400), width="stretch")
    st.caption("Chart shows up to 25 leading categories. Cumulative shares and the 80% threshold use all included categories.")
    st.dataframe(result, hide_index=True, width="stretch")
    st.download_button("Download Pareto CSV", csv_bytes(result.assign(**{"Category column": category, "Measure": measure or "Row count"})),
                       "pareto_summary.csv", "text/csv")


def report_panel(frame, source):
    st.caption("Generate a self-contained, printable HTML or PDF report for the current cleaned and filtered dataset.")
    with st.container(border=True):
        title = st.text_input("Report title", value="OpenDataKit analysis report", max_chars=150)
        sections = st.multiselect("Report sections", REPORT_SECTIONS, default=REPORT_SECTIONS[:3])
        preview = st.slider("Preview rows to include", 1, 50, 10, disabled="Data preview" not in sections)
    if not sections:
        st.info("Select at least one report section.")
        return
    stats = overview(frame)
    a, b, c = st.columns(3)
    a.metric("Rows in report scope", f"{stats['rows']:,}")
    b.metric("Columns in scope", stats["columns"])
    c.metric("Selected sections", len(sections))
    if "Data preview" in sections:
        st.warning("Your report will include actual data rows. Review sensitive information before sharing.")
    else:
        st.caption("No raw-row preview selected. Column names and selected statistics are included.")
    st.download_button("Download HTML report", build_report(frame, title.strip() or "OpenDataKit report", source, sections, preview),
                       "opendatakit_report.html", "text/html", type="primary")
    st.caption("PDF layout uses readable stacked fields. PDF previews include up to 20 columns; long fields are shortened and unsupported characters replaced. HTML preserves Unicode.")
    if st.button("Prepare PDF report"):
        try:
            with st.spinner("Preparing PDF..."):
                pdf = pdf_report(frame, title.strip() or "OpenDataKit report", source, sections, preview)
            st.download_button("Download PDF report", pdf, "opendatakit_report.pdf", "application/pdf", on_click="ignore")
        except ValueError as exc:
            st.warning(str(exc))
