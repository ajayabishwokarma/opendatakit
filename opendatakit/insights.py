"""Outlier, time-series and cohort comparison calculations."""
from dataclasses import dataclass
import numpy as np
import pandas as pd


def finite_numbers(series):
    """Convert numeric input to floats; exclude non-finite values."""
    return pd.to_numeric(series, errors="coerce").astype(float).replace([np.inf, -np.inf], np.nan)


@dataclass(frozen=True)
class Outliers:
    mask: pd.Series
    lower: float
    upper: float
    valid_count: int


def detect_outliers(series, method="IQR", threshold=1.5):
    values = finite_numbers(series)
    valid = values.dropna()
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("Threshold must be positive and finite.")
    if method == "IQR":
        if len(valid) < 4:
            raise ValueError("IQR needs at least four finite values.")
        q1, q3 = valid.quantile([.25, .75])
        spread = q3 - q1
        lower, upper = q1 - threshold * spread, q3 + threshold * spread
    elif method == "Z-score":
        if len(valid) < 3:
            raise ValueError("Z-score needs at least three finite values.")
        center, spread = valid.mean(), valid.std(ddof=0)
        lower, upper = center - threshold * spread, center + threshold * spread
    else:
        raise ValueError("Unknown detection method.")
    mask = (values.lt(lower) | values.gt(upper)).fillna(False)
    return Outliers(mask, float(lower), float(upper), len(valid))


def time_summary(frame, date, measure=None, group=None, frequency="Monthly", aggregation="Sum"):
    """Aggregate valid UTC dates into calendar periods; preserve empty measure totals."""
    periods = {"Daily": "D", "Weekly": "W-SUN", "Monthly": "M", "Quarterly": "Q", "Yearly": "Y"}
    if frequency not in periods:
        raise ValueError("Choose a supported time interval.")
    if pd.api.types.is_numeric_dtype(frame[date]):
        raise ValueError("Select a date column, not a numeric timestamp.")
    dates = pd.to_datetime(frame[date], errors="coerce", format="mixed", utc=True).dt.tz_convert(None)
    valid = dates.notna()
    excluded = int((~valid).sum())
    data = pd.DataFrame({"Period": dates[valid].dt.to_period(periods[frequency]).dt.start_time})
    if data.empty:
        return pd.DataFrame(columns=["Period", "Group", "Value"]), excluded
    if data["Period"].nunique() > 500:
        raise ValueError("Choose a broader time interval (maximum 500 periods).")
    if group is None:
        data["Group"] = "All records"
    else:
        values = frame.loc[valid, group].astype("string")
        missing = "(Missing)"
        while values.eq(missing).fillna(False).any():
            missing += " "
        data["Group"] = values.fillna(missing)
        if data["Group"].nunique() > 12:
            raise ValueError("Choose a group with at most 12 distinct categories.")
    keys = ["Group", "Period"]
    if aggregation == "Count":
        result = data.groupby(keys, sort=True).size()
    else:
        if measure is None or not pd.api.types.is_numeric_dtype(frame[measure]):
            raise ValueError("Choose a numeric measure.")
        data["measure"] = finite_numbers(frame.loc[valid, measure])
        grouped = data.groupby(keys, sort=True)["measure"]
        if aggregation == "Sum":
            result = grouped.sum(min_count=1)
        elif aggregation in {"Mean", "Median", "Min", "Max"}:
            result = grouped.agg(aggregation.lower())
        else:
            raise ValueError("Unknown aggregation.")
    return result.rename("Value").reset_index().sort_values(["Period", "Group"]).reset_index(drop=True), excluded


def comparison_groups(frame, category):
    return sorted(frame[category].dropna().astype(str).unique().tolist())


def compare_groups(frame, category, a, b, measure):
    """Compare the finite numeric observations in two distinct nonmissing categories."""
    if a == b:
        raise ValueError("Choose two different groups.")
    if not pd.api.types.is_numeric_dtype(frame[measure]):
        raise ValueError("Choose a numeric measure.")
    labels = frame[category].astype("string")
    values = finite_numbers(frame[measure])
    left = values[labels.eq(a).fillna(False)].dropna()
    right = values[labels.eq(b).fillna(False)].dropna()
    if left.empty or right.empty:
        raise ValueError("Both groups need at least one finite numeric value.")
    functions = {
        "Finite observations": lambda s: len(s),
        "Mean": lambda s: s.mean(),
        "Median": lambda s: s.median(),
        "Sum": lambda s: s.sum(),
        "Minimum": lambda s: s.min(),
        "Maximum": lambda s: s.max(),
    }
    records = []
    for label, fn in functions.items():
        x, y = float(fn(left)), float(fn(right))
        records.append({"Statistic": label, "Group A": x, "Group B": y, "B − A": y - x,
                        "Change vs A (%)": (y - x) / abs(x) * 100 if x != 0 else np.nan})
    return pd.DataFrame(records), left, right
