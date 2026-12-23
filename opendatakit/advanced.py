"""Regression, Pareto analysis and standalone report generation."""
from dataclasses import dataclass
from html import escape
import numpy as np
import pandas as pd

from opendatakit.core import overview, profile, numeric_summary
from opendatakit.insights import finite_numbers


@dataclass(frozen=True)
class RegressionResult:
    slope: float
    intercept: float
    r_squared: float
    rmse: float
    rows: pd.DataFrame


def linear_regression(frame, predictor, response):
    """Ordinary least squares with a single predictor; pairwise finite observations."""
    if predictor == response:
        raise ValueError("Choose different predictor and response columns.")
    paired = pd.DataFrame({"Predictor": finite_numbers(frame[predictor]),
                           "Actual": finite_numbers(frame[response])}).dropna()
    if len(paired) < 3:
        raise ValueError("At least three finite pairs are required.")
    x, y = paired["Predictor"].to_numpy(), paired["Actual"].to_numpy()
    dx, dy = x - x.mean(), y - y.mean()
    ss_x, ss_y = float(dx @ dx), float(dy @ dy)
    if not np.isfinite(ss_x) or ss_x <= 0:
        raise ValueError("The predictor must have nonzero finite variance.")
    if not np.isfinite(ss_y) or ss_y <= 0:
        raise ValueError("The response must have nonzero finite variance.")
    slope = float(dx @ dy / ss_x)
    intercept = float(y.mean() - slope * x.mean())
    predicted = y.mean() + slope * dx
    residual = y - predicted
    sse = float(residual @ residual)
    if not np.isfinite([slope, intercept, sse]).all():
        raise ValueError("Values are too large for a stable fit.")
    paired.insert(0, "Source row", paired.index.to_numpy())
    paired["Predicted"] = predicted
    paired["Residual"] = residual
    return RegressionResult(slope, intercept, 1 - sse / ss_y, float(np.sqrt(sse / len(y))), paired.reset_index(drop=True))


def pareto_summary(frame, category, measure=None):
    """Rank categories by count or nonnegative finite numeric totals."""
    labels = frame[category].astype("string")
    missing = "(Missing)"
    while labels.eq(missing).fillna(False).any():
        missing += " "
    labels = labels.fillna(missing)
    if labels.nunique() > 100:
        raise ValueError("Choose a category with at most 100 distinct values.")
    data = pd.DataFrame({"Category": labels})
    if measure is None:
        totals = data.groupby("Category").size()
    else:
        data["Value"] = finite_numbers(frame[measure])
        if data["Value"].lt(0).any():
            raise ValueError("Pareto totals require nonnegative values. Choose another measure or use row counts.")
        totals = data.groupby("Category")["Value"].sum(min_count=1).dropna()
    totals = totals.sort_values(ascending=False, kind="stable")
    total = totals.sum()
    if not np.isfinite(total) or total <= 0:
        raise ValueError("Pareto analysis requires a positive, finite total.")
    result = totals.rename("Value").reset_index()
    result["Share (%)"] = result.Value / total * 100
    result["Cumulative (%)"] = result["Share (%)"].cumsum().clip(upper=100)
    return result


REPORT_SECTIONS = ("Data quality", "Column profile", "Numeric statistics", "Data preview")


def build_report(frame, title, source, sections=REPORT_SECTIONS[:3], preview_rows=10):
    """Create a self-contained, escaped HTML snapshot of the current working dataset."""
    if not sections or any(section not in REPORT_SECTIONS for section in sections):
        raise ValueError("Choose at least one valid report section.")
    preview_rows = max(1, min(int(preview_rows), 50))
    stats = overview(frame)
    completeness = "N/A" if stats["completeness"] is None else f'{stats["completeness"]:.1f}%'
    tables = {
        "Data quality": lambda: pd.DataFrame({"Metric": ["Rows", "Columns", "Missing cells", "Duplicate rows", "Completeness"],
            "Value": [stats["rows"], stats["columns"], stats["missing"], stats["duplicates"], completeness]}),
        "Column profile": lambda: profile(frame),
        "Numeric statistics": lambda: numeric_summary(frame),
        "Data preview": lambda: frame.head(preview_rows),
    }
    content = []
    for section in sections:
        table = tables[section]()
        body = "<p>No numeric statistics available.</p>" if section == "Numeric statistics" and table.empty else table.to_html(
            index=False, escape=True, border=0, float_format=lambda n: f"{n:.4g}", na_rep="—")
        detail = f"<p>First {min(preview_rows, len(frame))} rows of the working dataset.</p>" if section == "Data preview" else ""
        content.append(f'<section><h2>{escape(section)}</h2>{detail}<div class="table-wrap">{body}</div></section>')
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(title)}</title><style>
*{{box-sizing:border-box}}body{{background:#f3f6fa;color:#173448;font:15px system-ui,sans-serif;margin:0}}
main{{max-width:1100px;margin:auto;padding:24px}}header{{background:#12364b;color:white;border-radius:14px;padding:24px}}
h1{{margin:0;font-size:30px}}header p{{margin:10px 0 0;color:#d5e8ed;overflow-wrap:anywhere}}
section{{background:white;border:1px solid #dce7ed;border-radius:12px;padding:18px;margin:16px 0}}
h2{{margin:0 0 14px;font-size:20px}}.table-wrap{{overflow:auto}}table{{border-collapse:collapse;width:100%;text-align:left}}
th,td{{padding:9px;border-bottom:1px solid #e2e8f0;text-align:left;overflow-wrap:anywhere;max-width:320px}}
th{{background:#e7f3f1}}footer{{font-size:12px;color:#526879}}@media print{{body{{background:white}}main{{padding:0}}section{{break-inside:avoid}}}}
</style></head><body><main><header><h1>{escape(title)}</h1><p>Source: {escape(source)} · {len(frame):,} working rows</p></header>
{''.join(content)}<footer>Generated by OpenDataKit. This is a snapshot of the cleaned and filtered dataset, not a validated audit.</footer></main></body></html>"""
    return html.encode("utf-8")
