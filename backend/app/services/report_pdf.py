"""PDF report generator for LeafScan AI scan results."""

from __future__ import annotations

import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.prediction import HistoryRecord


def generate_scan_pdf(record: HistoryRecord) -> bytes:
    """Render a structured LeafScan AI PDF report and return raw PDF bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="LeafScan AI Plant Health Report")
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("LeafScan AI – Plant Health Analysis Report", styles["Title"]))
    elements.append(Spacer(1, 12))

    summary_rows = [
        ["Plant Name", record.plant_name],
        ["Scientific Name", record.scientific_name],
        ["Health Status", record.health_status],
        ["Detected Condition", record.disease_name],
        ["AI Confidence", f"{int(round(record.confidence_score * 100))}%"],
        ["Edibility Category", record.edibility_category],
        ["Scan Timestamp", record.scan_timestamp],
    ]
    if record.severity:
        summary_rows.insert(4, ["Disease Severity", record.severity.title()])

    table = Table(summary_rows, colWidths=[160, 340])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8F5E9")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1B5E20")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C8E6C9")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 14))

    def add_section(title: str, items: list[str]) -> None:
        if not items:
            return
        elements.append(Paragraph(title, styles["Heading2"]))
        for item in items:
            elements.append(Paragraph(f"• {item}", styles["Normal"]))
        elements.append(Spacer(1, 8))

    add_section("Visible Symptoms", record.visible_symptoms)
    add_section("Possible Causes", record.possible_causes)
    add_section("Recommended Treatment & Care", record.treatment_recommendations)
    add_section("Prevention Methods", record.prevention_methods)

    elements.append(Spacer(1, 10))
    elements.append(Paragraph("Food Safety & Model Disclaimer", styles["Heading3"]))
    elements.append(
        Paragraph(
            "Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or "
            "microbial contamination. Consult a qualified agricultural expert before taking "
            "crop protection actions or consuming any plant part.",
            styles["Normal"],
        )
    )

    doc.build(elements)
    return buf.getvalue()
