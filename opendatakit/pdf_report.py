"""Generate a section-based, paginated PDF report in memory."""
from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from opendatakit.advanced import REPORT_SECTIONS
from opendatakit.core import overview, profile, numeric_summary


def pdf_report(frame, title, source, sections=REPORT_SECTIONS[:3], preview_rows=10):
    if not sections or any(s not in REPORT_SECTIONS for s in sections):
        raise ValueError("Select at least one valid section.")
    out = BytesIO()
    styles = getSampleStyleSheet()
    styles["Normal"].fontSize = 9
    styles["Normal"].leading = 13
    styles["Heading2"].textColor = colors.HexColor("#075D62")
    def plain(value, limit=240):
        # Core PDF fonts cover Western European characters, not all Unicode.
        if pd.isna(value):
            value = "Missing"
        value = str(value).replace("\x00", "").encode("cp1252", "replace").decode("cp1252")
        return escape(value[:limit] + ("..." if len(value) > limit else ""))
    def p(value, style="Normal"):
        return Paragraph(plain(value), styles[style])
    story = [p(title, "Title"), p(f"Source: {source} | {len(frame):,} working rows"), Spacer(1, 8),
             p("Exploratory snapshot. Long fields are shortened; unsupported characters are replaced with ?.")]
    stats = overview(frame)
    tables = {
        "Data quality": lambda: pd.DataFrame({"Metric": list(stats), "Value": list(stats.values())}),
        "Column profile": lambda: profile(frame),
        "Numeric statistics": lambda: numeric_summary(frame),
        "Data preview": lambda: frame.head(min(50, max(1, int(preview_rows)))).iloc[:, :20],
    }
    for section in sections:
        story.append(p(section, "Heading2"))
        table = tables[section]()
        if section == "Data preview" and len(frame.columns) > 20:
            story.append(p("PDF preview is limited to the first 20 columns; use HTML for all columns."))
        if table.empty:
            story.append(p("No rows in this section."))
        for idx, row in enumerate(table.itertuples(index=False, name=None), 1):
            if section == "Data preview":
                story.append(p(f"Preview row {idx}", "Heading3"))
            # One field per line avoids wide table clipping and allows page breaks.
            for col, value in zip(table.columns, row):
                story.append(Paragraph(f"<b>{plain(col, 100)}:</b> {plain(value)}", styles["Normal"]))
            story.append(Spacer(1, 5))
    def footer(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.HexColor("#486576"))
        canvas.drawString(40, 24, "OpenDataKit | Analysis report")
        canvas.drawRightString(A4[0] - 40, 24, f"Page {doc.page}")
    SimpleDocTemplate(out, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=42, bottomMargin=42,
                      title=str(title)[:150]).build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()
