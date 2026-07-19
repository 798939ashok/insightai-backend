import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

BRAND_TEAL = colors.HexColor("#0D9488")


def generate_pdf_report(output_path: str, dataset_type: str, kpis: list[dict], recent_rows: list[dict]):
    doc = SimpleDocTemplate(output_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("InsightAI — Business Intelligence Report", styles["Title"]))
    elements.append(Paragraph(f"Dataset type: {dataset_type}", styles["Normal"]))
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Key Performance Indicators", styles["Heading2"]))
    kpi_data = [["Metric", "Value"]] + [[k["label"], k["value"]] for k in kpis]
    kpi_table = Table(kpi_data, colWidths=[8 * cm, 6 * cm])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 20))

    if recent_rows:
        elements.append(Paragraph("Recent Records", styles["Heading2"]))
        cols = list(recent_rows[0].keys())[:6]  # keep the page readable
        row_data = [cols] + [[str(r.get(c, "")) for c in cols] for r in recent_rows[:10]]
        row_table = Table(row_data, repeatRows=1)
        row_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A1F2E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
        ]))
        elements.append(row_table)

    doc.build(elements)
    return output_path
