"""Plotly chart factories with explicit aggregation and size limits."""
import pandas as pd
import plotly.express as px

CHART_LIMIT = 5000
CATEGORY_LIMIT = 25
PALETTE = ["#0F766E", "#2563EB", "#F59E0B", "#7C3AED", "#E11D48"]


def make_chart(frame, kind, x, y=None, aggregation="Sum"):
    if kind in {"Bar", "Pie"}:
        source = frame[[x]].copy()
        source[x] = source[x].astype("string").fillna("(Missing)")
        if aggregation == "Count":
            grouped = source.groupby(x).size()
        else:
            if y is None or not pd.api.types.is_numeric_dtype(frame[y]):
                raise ValueError("Choose a numeric measure.")
            # Use an internal column to avoid collisions with dataset headers.
            source = pd.DataFrame({"category": source[x], "measure": frame[y]})
            grouped = source.groupby("category")["measure"].agg(
                {"Sum": "sum", "Mean": "mean", "Median": "median"}[aggregation])
        grouped = grouped.dropna().sort_values(ascending=False).head(CATEGORY_LIMIT)
        data = pd.DataFrame({"category": grouped.index.astype(str), "value": grouped.values})
        labels = {"category": x, "value": "Row count" if aggregation == "Count" else f"{aggregation} of {y}"}
        if kind == "Pie":
            if (data["value"] < 0).any() or data["value"].sum() <= 0:
                raise ValueError("Pie charts require non-negative values with a positive total.")
            fig = px.pie(data, names="category", values="value", hole=0.45, labels=labels,
                         color_discrete_sequence=PALETTE)
        else:
            fig = px.bar(data, x="category", y="value", labels=labels, color_discrete_sequence=PALETTE)
    else:
        data = frame[list(dict.fromkeys([x] + ([y] if y else [])))].dropna()
        if len(data) > CHART_LIMIT:
            data = data.sample(CHART_LIMIT, random_state=42)
        if kind == "Histogram":
            fig = px.histogram(data, x=x, color_discrete_sequence=PALETTE)
        elif kind == "Scatter":
            fig = px.scatter(data, x=x, y=y, opacity=0.7, color_discrete_sequence=PALETTE)
        elif kind == "Line":
            fig = px.line(data.sort_values(x), x=x, y=y, markers=True, color_discrete_sequence=PALETTE)
        elif kind == "Box":
            fig = px.box(data, y=x, color_discrete_sequence=PALETTE)
        else:
            raise ValueError("Unknown chart type.")
    fig.update_layout(template="plotly_white", margin=dict(l=12, r=12, t=24, b=12), height=440)
    return fig
