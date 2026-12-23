"""File loading, data cleaning, profiling and spreadsheet-safe exports."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
import zipfile

import numpy as np
import pandas as pd

MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 100_000
MAX_COLUMNS = 200
MAX_CELLS = 2_000_000


def file_kind(data: bytes, name: str) -> str:
    """Validate extension and size before parsing."""
    if not data:
        raise ValueError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise ValueError("File exceeds the 20 MiB limit.")
    ext = Path(name).suffix.lower()
    if ext not in {".csv", ".xlsx", ".xls"}:
        raise ValueError("Choose a CSV, XLSX or XLS file.")
    if ext == ".xlsx":
        with zipfile.ZipFile(BytesIO(data)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 150 * 1024**2:
                raise ValueError("Expanded workbook exceeds 150 MiB.")
    return ext


def sheet_names(data: bytes, name: str) -> list[str]:
    ext = file_kind(data, name)
    if ext == ".csv":
        return []
    with pd.ExcelFile(BytesIO(data), engine="openpyxl" if ext == ".xlsx" else "xlrd") as book:
        return book.sheet_names


def unique_headers(columns, normalize=False) -> list[str]:
    """Return stable, non-empty, unique string column names."""
    result, used = [], set()
    for column in columns:
        base = str(column).strip()
        if normalize:
            base = re.sub(r"[^\w]+", "_", base.lower()).strip("_")
        base = base or "column"
        name, suffix = base, 2
        while name in used:
            name = f"{base}_{suffix}"
            suffix += 1
        result.append(name)
        used.add(name)
    return result


def load_data(data: bytes, name: str, *, sheet=0, separator=",", encoding="utf-8-sig") -> pd.DataFrame:
    ext = file_kind(data, name)
    if ext == ".csv":
        frame = pd.read_csv(BytesIO(data), sep=separator, encoding=encoding, nrows=MAX_ROWS + 1)
    else:
        frame = pd.read_excel(BytesIO(data), sheet_name=sheet,
                              engine="openpyxl" if ext == ".xlsx" else "xlrd", nrows=MAX_ROWS + 1)
    rows, cols = frame.shape
    if cols == 0 or rows > MAX_ROWS or cols > MAX_COLUMNS or rows * cols > MAX_CELLS:
        raise ValueError("Dataset must have 1–200 columns, at most 100,000 rows and 2 million cells.")
    frame.columns = unique_headers(frame.columns)
    return frame


@dataclass(frozen=True)
class CleanOptions:
    drop_columns: tuple[str, ...] = ()
    trim_text: bool = True
    normalize_headers: bool = False
    remove_duplicates: bool = True
    numeric_columns: tuple[str, ...] = ()
    date_columns: tuple[str, ...] = ()
    missing: str = "Keep"
    missing_columns: tuple[str, ...] = ()


def clean_data(frame: pd.DataFrame, options: CleanOptions) -> tuple[pd.DataFrame, dict]:
    """Apply deterministic transformations to a copy; never mutate input."""
    out = frame.copy(deep=True).drop(columns=list(options.drop_columns))
    if out.shape[1] == 0:
        raise ValueError("Keep at least one column.")
    if set(options.numeric_columns) & set(options.date_columns):
        raise ValueError("A column cannot be converted to both number and date.")
    if options.trim_text:
        for col in out.select_dtypes(include=["object", "string"]).columns:
            out[col] = out[col].map(lambda v: v.strip() if isinstance(v, str) else v)
            out[col] = out[col].replace(r"^\s*$", np.nan, regex=True)
    invalid = 0
    for cols, converter in [
        (options.numeric_columns, lambda s: pd.to_numeric(s, errors="coerce")),
        (options.date_columns, lambda s: pd.to_datetime(s, errors="coerce", format="mixed", utc=True).dt.tz_localize(None)),
    ]:
        for col in cols:
            converted = converter(out[col])
            invalid += int((out[col].notna() & converted.isna()).sum())
            out[col] = converted
    targets = list(options.missing_columns)
    before = len(out)
    filled = 0
    if options.missing == "Drop rows" and targets:
        out = out.dropna(subset=targets)
    elif options.missing in {"Median / mode", "Zero (numeric only)"}:
        for col in targets:
            series = out[col]
            numeric = pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)
            if options.missing == "Zero (numeric only)":
                if not numeric:
                    continue
                value = 0
            elif numeric:
                value = series.median() if series.notna().any() else np.nan
            else:
                modes = series.mode(dropna=True)
                value = modes.iloc[0] if not modes.empty else np.nan
            if pd.notna(value):
                filled += int(series.isna().sum())
                out[col] = series.fillna(value)
    removed_missing = before - len(out)
    before = len(out)
    if options.remove_duplicates:
        out = out.drop_duplicates()
    removed_duplicates = before - len(out)
    if options.normalize_headers:
        out.columns = unique_headers(out.columns, normalize=True)
    out = out.reset_index(drop=True)
    return out, {
        "rows removed for missing values": removed_missing,
        "duplicate rows removed": removed_duplicates,
        "missing cells filled": filled,
        "conversion failures (set to missing)": invalid,
        "columns removed": len(options.drop_columns),
    }


def overview(frame: pd.DataFrame) -> dict:
    cells = frame.size
    missing = int(frame.isna().sum().sum())
    return {"rows": len(frame), "columns": len(frame.columns), "missing": missing,
            "duplicates": int(frame.duplicated().sum()) if len(frame.columns) else 0,
            "completeness": 100 * (cells - missing) / cells if cells else None}


def profile(frame: pd.DataFrame) -> pd.DataFrame:
    rows = len(frame)
    return pd.DataFrame({
        "column": frame.columns,
        "type": frame.dtypes.astype(str).tolist(),
        "non_null": frame.notna().sum().tolist(),
        "missing": frame.isna().sum().tolist(),
        "missing_pct": (frame.isna().sum() * 100 / rows).round(2).tolist() if rows else [0.0] * len(frame.columns),
        "unique": frame.nunique(dropna=True).tolist(),
    })


def numeric_summary(frame: pd.DataFrame) -> pd.DataFrame:
    numeric = frame.select_dtypes(include="number")
    if numeric.empty or not len(numeric.columns):
        return pd.DataFrame()
    return numeric.describe().T.rename_axis("column").reset_index()


def spreadsheet_safe(frame: pd.DataFrame) -> pd.DataFrame:
    """Prefix spreadsheet-formula-like text with an apostrophe, including headers."""
    def protect(value):
        if isinstance(value, str) and (
            value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
        ):
            return "'" + value
        return value
    safe = frame.copy()
    for col in safe.select_dtypes(include=["object", "string"]).columns:
        safe[col] = safe[col].map(protect)
    safe.columns = [protect(name) for name in safe.columns]
    return safe


def csv_bytes(frame: pd.DataFrame) -> bytes:
    return spreadsheet_safe(frame).to_csv(index=False).encode("utf-8-sig")


def excel_bytes(frame: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        spreadsheet_safe(frame).to_excel(writer, sheet_name="Cleaned data", index=False)
        spreadsheet_safe(profile(frame)).to_excel(writer, sheet_name="Column profile", index=False)
        spreadsheet_safe(numeric_summary(frame)).to_excel(writer, sheet_name="Numeric summary", index=False)
    return buffer.getvalue()
