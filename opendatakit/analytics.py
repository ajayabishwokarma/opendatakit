"""Reusable filtering, pivot-table and correlation tools."""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class FilterRule:
    column: str
    operation: str
    value: object = None


def filter_data(frame: pd.DataFrame, rules: list[FilterRule]) -> pd.DataFrame:
    """Combine filters using AND without mutating the input."""
    mask = pd.Series(True, index=frame.index)
    for rule in rules:
        series = frame[rule.column]
        if rule.operation == "Contains":
            match = series.astype("string").str.contains(str(rule.value), case=False, regex=False, na=False)
        elif rule.operation == "Equals":
            match = series.astype("string").str.casefold().eq(str(rule.value).casefold())
        elif rule.operation == "Between":
            lo, hi = rule.value
            if lo > hi:
                raise ValueError("Range minimum must not exceed its maximum.")
            match = series.between(lo, hi)
        elif rule.operation == "Missing":
            match = series.isna()
        elif rule.operation == "Not missing":
            match = series.notna()
        else:
            raise ValueError("Unknown filter operation.")
        mask &= match.fillna(False)
    return frame.loc[mask].copy().reset_index(drop=True)


def pivot_summary(frame, row, column=None, measure=None, aggregation="Count"):
    """Summarize row counts or a numeric measure across one or two dimensions."""
    if row == column:
        raise ValueError("Choose different row and column dimensions.")
    if aggregation != "Count" and (measure is None or not pd.api.types.is_numeric_dtype(frame[measure])):
        raise ValueError("Choose a numeric measure.")
    # Internal names avoid collisions with imported headers. The visible missing
    # label is reserved when needed to avoid conflating a real category with NA.
    def categories(series):
        values = series.astype("string")
        missing_label = "(Missing)"
        while values.eq(missing_label).fillna(False).any():
            missing_label += " "
        return values.fillna(missing_label)

    data = pd.DataFrame({"row": categories(frame[row])})
    if data["row"].nunique() > 100:
        raise ValueError("Use a row dimension with at most 100 distinct categories.")
    keys = ["row"]
    if column is not None:
        data["column"] = categories(frame[column])
        if data["column"].nunique() > 30:
            raise ValueError("Use a column dimension with at most 30 distinct categories.")
        keys.append("column")
    if aggregation == "Count":
        result = data.groupby(keys, sort=True).size()
        result_label = "Row count"
    else:
        data["measure"] = frame[measure]
        groups = data.groupby(keys, sort=True)["measure"]
        if aggregation == "Sum":
            result = groups.sum(min_count=1)
        elif aggregation in {"Mean", "Median", "Min", "Max"}:
            result = groups.agg(aggregation.lower())
        else:
            raise ValueError("Unknown aggregation.")
        result_label = f"{aggregation} of {measure}"
    if column is None:
        # Keep names unique even when the dimension's name equals the result label.
        if result_label == row:
            result_label += " (value)"
        return result.rename(result_label).rename_axis(row).reset_index()
    result = result.unstack()
    if aggregation == "Count":
        result = result.fillna(0).astype("int64")
    result.index.name = row
    result.columns.name = column
    # Export uses a normal DataFrame rather than a MultiIndex.
    used = {row}
    labels = []
    for original in result.columns:
        label = str(original)
        while label in used:
            label += " (group)"
        labels.append(label)
        used.add(label)
    result.columns = labels
    return result.reset_index()


def correlation_summary(frame, columns, method="pearson"):
    """Pairwise correlation and corresponding finite observation counts."""
    if method not in {"pearson", "spearman"}:
        raise ValueError("Choose Pearson or Spearman.")
    if not 2 <= len(columns) <= 15:
        raise ValueError("Choose 2–15 numeric columns.")
    numeric = frame[list(columns)].astype(float).replace([np.inf, -np.inf], np.nan)
    counts = numeric.notna().astype("int64").T @ numeric.notna().astype("int64")
    return numeric.corr(method=method, min_periods=3), counts
