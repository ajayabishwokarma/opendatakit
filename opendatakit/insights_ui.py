"""Interactive Streamlit panels for advanced insight tools."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from opendatakit.core import csv_bytes
from opendatakit.insights import detect_outliers, finite_numbers, time_summary, comparison_groups, compare_groups

TEAL = "#087E78"
BLUE = "#3568B3"
ORANGE = "#DB7942"
COLORS = [TEAL, BLUE, ORANGE, "#8E5AB7", "#64748B", "#B05F85", "#A18A2F", "#3992AA", "#6C8E4D", "#394C75", "#C75E59", "#836A51"]


def style_chart(fig, height=340):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=18, r=18, t=20, b=25),
                      font=dict(color="#19364C"), paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                      legend=dict(orientation="h", y=-.21, x=0))
    return fig


def outlier_panel(frame):
    st.caption("Spot unusual numeric observations without deleting or changing your dataset.")
    numeric = list(frame.select_dtypes(include="number").columns)
    if not numeric or frame.empty:
        st.info("Load data with a numeric column to detect outliers.")
        return
    with st.container(border=True):
        a, b, c = st.columns(3)
        column = a.selectbox("Outlier measure", numeric, index=numeric.index("revenue") if "revenue" in numeric else 0)
        method = b.selectbox("Detection method", ["IQR", "Z-score"])
        threshold = c.slider("Threshold multiplier", 0.5, 4.0, 1.5 if method == "IQR" else 3.0, .25, key=f"outlier_threshold_{method}")
    try:
        result = detect_outliers(frame[column], method, threshold)
    except ValueError as exc:
        st.info(str(exc))
        return
    flagged = frame.loc[result.mask]
    a, b, c = st.columns(3)
    a.metric("Flagged observations", f"{len(flagged):,}")
    b.metric("Share of finite values", f"{len(flagged) / result.valid_count:.1%}")
    c.metric("Finite observations", f"{result.valid_count:,}")
    values = finite_numbers(frame[column])
    normal = values[~result.mask].dropna()
    unusual = values[result.mask].dropna()
    fig = go.Figure()
    for label, series, color in [("Within bounds", normal, TEAL), ("Flagged", unusual, ORANGE)]:
        if len(series):
            fig.add_trace(go.Box(x=series.sample(min(len(series), 5000), random_state=42), name=label,
                                 marker_color=color, boxpoints="outliers"))
    for value in (result.lower, result.upper):
        fig.add_vline(x=value, line_dash="dash", line_color=BLUE)
    fig.update_xaxes(title=column)
    st.plotly_chart(style_chart(fig, 280), width="stretch")
    st.caption(f"Detection bounds: {result.lower:,.4g} to {result.upper:,.4g}. Missing and infinite values are excluded. A flag is a review signal, not proof of an error. Plot samples up to 5,000 values per group.")
    if flagged.empty:
        st.success("No observations flagged with these settings.")
    else:
        st.dataframe(flagged.head(1000), hide_index=True, width="stretch")
        st.download_button("Download flagged rows", csv_bytes(flagged), "flagged_rows.csv", "text/csv")


def trend_panel(frame):
    st.caption("Compare calendar periods and group time series by a category.")
    date_candidates = [c for c in frame.columns if not pd.api.types.is_numeric_dtype(frame[c])]
    numeric = list(frame.select_dtypes(include="number").columns)
    if not date_candidates or frame.empty:
        st.info("A date or text-date column is required. Convert dates in Clean data if needed.")
        return
    preferred = next((c for c in date_candidates if pd.api.types.is_datetime64_any_dtype(frame[c]) or "date" in c.lower()), date_candidates[0])
    with st.container(border=True):
        a, b, c = st.columns(3)
        date = a.selectbox("Trend date", date_candidates, index=date_candidates.index(preferred))
        frequency = b.selectbox("Time interval", ["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"], index=2)
        aggregation = c.selectbox("Trend aggregation", ["Count"] + (["Sum", "Mean", "Median", "Min", "Max"] if numeric else []), index=1 if numeric else 0)
        d, e = st.columns(2)
        measure = d.selectbox("Trend measure", numeric, index=numeric.index("revenue") if "revenue" in numeric else 0) if aggregation != "Count" else None
        group = e.selectbox("Trend group", [None] + [c for c in frame.columns if c != date and c != measure],
                            format_func=lambda c: "All records" if c is None else c)
    try:
        result, excluded = time_summary(frame, date, measure, group, frequency, aggregation)
    except ValueError as exc:
        st.info(str(exc))
        return
    if result.empty:
        st.info("No valid dates in the selected column.")
        return
    a, b, c = st.columns(3)
    a.metric("Calendar periods", result["Period"].nunique())
    b.metric("Series", result["Group"].nunique())
    c.metric("Excluded date rows", excluded)
    fig = go.Figure()
    for i, (name, subset) in enumerate(result.groupby("Group", sort=True)):
        # Reindex to all observed periods; do not imply zero where a group is absent.
        all_periods = pd.DatetimeIndex(result["Period"].unique()).sort_values()
        values = subset.set_index("Period")["Value"].reindex(all_periods)
        fig.add_trace(go.Scatter(x=all_periods, y=values, name=name, mode="lines+markers",
                                 connectgaps=False, line=dict(color=COLORS[i % len(COLORS)], width=2.7)))
    fig.update_yaxes(title="Row count" if aggregation == "Count" else f"{aggregation} of {measure}")
    fig.update_xaxes(title=frequency)
    st.plotly_chart(style_chart(fig, 380), width="stretch")
    st.caption("Only observed calendar periods are shown; gaps represent missing group values, not zero. Dates use UTC; review ambiguous date formats before analysis.")
    st.dataframe(result.head(1000), hide_index=True, width="stretch")
    st.download_button("Download trend CSV", csv_bytes(result), "trend_summary.csv", "text/csv")


def comparison_panel(frame):
    st.caption("Compare two categories from the working dataset with a side-by-side numeric summary.")
    numeric = list(frame.select_dtypes(include="number").columns)
    categories = [c for c in frame.columns if 2 <= frame[c].nunique(dropna=True) <= 100]
    if not numeric or not categories or frame.empty:
        st.info("Choose data with a numeric measure and a column containing 2–100 distinct categories.")
        return
    with st.container(border=True):
        a, b = st.columns(2)
        category = a.selectbox("Compare by", categories, index=categories.index("region") if "region" in categories else 0)
        measure = b.selectbox("Compare measure", numeric, index=numeric.index("revenue") if "revenue" in numeric else 0)
        groups = comparison_groups(frame, category)
        if len(groups) < 2:
            st.info("Select a different comparison column.")
            return
        c, d = st.columns(2)
        first = c.selectbox("Group A", groups)
        second = d.selectbox("Group B", [v for v in groups if v != first])
    try:
        summary, left, right = compare_groups(frame, category, first, second, measure)
    except ValueError as exc:
        st.info(str(exc))
        return
    a, b, c = st.columns(3)
    a.metric("Group A mean", f"{left.mean():,.2f}")
    b.metric("Group B mean", f"{right.mean():,.2f}")
    c.metric("Mean difference (B − A)", f"{right.mean() - left.mean():+,.2f}")
    st.text(f"Group A: {first}  •  Group B: {second}")
    fig = go.Figure()
    for label, series, color in [(first, left, TEAL), (second, right, BLUE)]:
        fig.add_trace(go.Box(y=series.sample(min(len(series), 5000), random_state=42), name=label,
                             marker_color=color, boxpoints="outliers"))
    fig.update_yaxes(title=measure)
    st.plotly_chart(style_chart(fig, 330), width="stretch")
    st.dataframe(summary, hide_index=True, width="stretch", column_config={
        "Change vs A (%)": st.column_config.NumberColumn("Change vs A (%)", format="%.2f%%")
    })
    st.caption("Percent change is relative to the absolute Group A value; undefined when A is zero. Metrics exclude missing and infinite observations. Box plots sample up to 5,000 values per group.")
    exported = summary.assign(**{"Category": category, "Measure": measure, "Group A label": first, "Group B label": second})
    st.download_button("Download comparison CSV", csv_bytes(exported), "group_comparison.csv", "text/csv")
