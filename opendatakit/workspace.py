"""Bounded, non-destructive profiling, SQL, joins and forecasting."""
import sqlite3
import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from opendatakit.core import MAX_ROWS, MAX_COLUMNS, MAX_CELLS, profile, unique_headers
from opendatakit.insights import finite_numbers, time_summary


def deep_profile(frame):
    """Profile all columns; distinguish missing, distinct and non-finite values."""
    result = profile(frame)
    result["unique_pct_of_present"] = (result["unique"] / result["non_null"].replace(0, np.nan) * 100).round(2)
    issues, nonfinite = [], []
    for col in frame:
        s = frame[col]
        flags = []
        if s.isna().any():
            flags.append("Missing values")
        if s.nunique(dropna=True) == 1:
            flags.append("Constant")
        if len(s) and s.notna().all() and s.nunique() == len(s):
            flags.append("Unique values")
        n = int(np.isinf(s.to_numpy(dtype=float, na_value=np.nan)).sum()) if pd.api.types.is_numeric_dtype(s) else 0
        if n:
            flags.append("Infinite values")
        nonfinite.append(n)
        issues.append("; ".join(flags) or "No flagged conditions")
    result["infinite"] = nonfinite
    result["flags"] = issues
    return result


_SQL_FUNCTIONS = set("""abs avg coalesce count date datetime glob group_concat hex ifnull
    instr julianday length like lower ltrim max min nullif printf quote replace round
    rtrim strftime substr substring sum time total trim typeof unicode upper
    row_number rank dense_rank lag lead first_value last_value nth_value ntile
    percent_rank cume_dist concat concat_ws iif sign mod sqrt pow power floor ceil
    ceiling ln log log10 exp""".split())


def sql_query(frame, query, max_rows=5000):
    """Run one read-only SQLite query against a private in-memory dataset table."""
    if not query.strip() or len(query) > 20_000:
        raise ValueError("Enter a query of 1–20,000 characters.")
    if not 1 <= max_rows <= 5000:
        raise ValueError("Choose a result limit between 1 and 5,000.")
    if len(set(str(c).lower() for c in frame.columns)) != len(frame.columns):
        raise ValueError("SQLite requires case-insensitively unique column names. Normalize headers or remove collisions.")
    conn = sqlite3.connect(":memory:")
    try:
        frame.to_sql("dataset", conn, index=False)
        conn.execute("PRAGMA query_only = ON")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
        conn.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 200)
        conn.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 20)
        deadline = time.monotonic() + 3
        conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        def authorize(action, a, b, db, trigger):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and db == "main" and a == "dataset":
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and (b or "").lower() in _SQL_FUNCTIONS:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        conn.set_authorizer(authorize)
        cursor = conn.execute(query)
        if cursor.description is None:
            raise ValueError("Only SELECT queries are supported.")
        headers = unique_headers([c[0] for c in cursor.description])
        limit = min(max_rows, 100_000 // len(headers))
        rows, size, truncated = [], 0, False
        for row in cursor:
            size += sum(len(v.encode("utf-8")) if isinstance(v, str) else len(v) if isinstance(v, bytes) else 24 for v in row)
            if len(rows) >= limit or size > 10_000_000:
                truncated = True
                break
            rows.append(row)
        return pd.DataFrame(rows, columns=headers), truncated
    except (sqlite3.Error, pd.errors.DatabaseError, OverflowError) as exc:
        raise ValueError(f"SQL query could not run: {exc}") from exc
    finally:
        conn.close()


def join_datasets(left, right, left_keys, right_keys, how="left"):
    """Join complete, compatible keys; reject many-to-many and oversized results."""
    if how not in {"left", "right", "inner", "outer"}:
        raise ValueError("Choose a supported join type.")
    if not left_keys or len(left_keys) != len(right_keys) or len(set(left_keys)) != len(left_keys) or len(set(right_keys)) != len(right_keys):
        raise ValueError("Select the same number of distinct keys on both sides.")
    if left[list(left_keys)].isna().any().any() or right[list(right_keys)].isna().any().any():
        raise ValueError("Join keys contain missing values. Clean or filter them before joining.")
    lkey, rkey = list(left_keys), list(right_keys)
    l_many, r_many = left.duplicated(lkey).any(), right.duplicated(rkey).any()
    if l_many and r_many:
        raise ValueError("Many-to-many joins are disabled. Make keys unique on at least one side.")
    validation = "many_to_one" if l_many else "one_to_many" if r_many else "one_to_one"
    # Bound output before materializing a merge, using key-only frames.
    try:
        key_left, key_right = left[lkey].copy(), right[rkey].copy()
        key_left.columns = key_right.columns = list(range(len(lkey)))
        count = len(key_left.merge(key_right, on=list(key_left.columns), how=how, validate=validation))
        width = len(left.columns) + len(right.columns) - sum(a == b for a, b in zip(lkey, rkey))
        if count > MAX_ROWS or width > MAX_COLUMNS or count * width > MAX_CELLS:
            raise ValueError("The joined result would exceed the dataset size limits.")
        result = left.merge(right, left_on=lkey, right_on=rkey, how=how, suffixes=("_left", "_right"), validate=validation)
    except (TypeError, pd.errors.MergeError) as exc:
        raise ValueError(f"Join keys are incompatible or column suffixes collide: {exc}") from exc
    return result, validation


@dataclass(frozen=True)
class Forecast:
    history: pd.DataFrame
    forecast: pd.DataFrame
    mae: float
    baseline_mae: float
    test_periods: int
    excluded_dates: int


def forecast_series(frame, date, measure, frequency="Monthly", aggregation="Sum", method="Linear trend", horizon=3):
    """Extrapolate regularly spaced aggregates and evaluate on a chronological holdout."""
    if method not in {"Linear trend", "Last observation"} or not 1 <= horizon <= 24:
        raise ValueError("Choose a supported model and a horizon of 1–24 periods.")
    periods = {"Daily": "D", "Weekly": "W-SUN", "Monthly": "M", "Quarterly": "Q", "Yearly": "Y"}
    if frequency not in periods:
        raise ValueError("Invalid calendar frequency.")
    history, excluded = time_summary(frame, date, measure, frequency=frequency, aggregation=aggregation)
    if len(history) < 6:
        raise ValueError("At least six consecutive observed periods are required. Try a different frequency or dataset.")
    index = pd.PeriodIndex(history.Period, freq=periods[frequency])
    if not np.all(np.diff(index.asi8) == 1):
        raise ValueError("History has missing calendar periods; choose a continuous range or broader interval.")
    y = history.Value.to_numpy(dtype=float)
    if not np.isfinite(y).all():
        raise ValueError("Every period needs a finite aggregate; review missing or infinite values.")
    def predict(values, steps):
        if method == "Last observation":
            return np.repeat(values[-1], steps)
        x = np.arange(len(values), dtype=float)
        coef = np.polyfit(x, values, 1)
        return np.polyval(coef, np.arange(len(values), len(values) + steps))
    holdout = max(1, len(y) // 5)
    train, actual = y[:-holdout], y[-holdout:]
    mae = float(np.mean(np.abs(actual - predict(train, holdout))))
    baseline = float(np.mean(np.abs(actual - train[-1])))
    predicted = predict(y, horizon)
    if not np.isfinite(np.r_[predicted, mae, baseline]).all():
        raise ValueError("Values are too large for stable forecasting.")
    future = pd.period_range(index[-1] + 1, periods=horizon, freq=index.freq).start_time
    return Forecast(history[["Period", "Value"]], pd.DataFrame({"Period": future, "Forecast": predicted}), mae, baseline, holdout, excluded)
