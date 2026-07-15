"""Genera el reporte PDF de estudiantes en riesgo con ReportLab (RF-09)."""
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

RISK_COLORS = {"low": colors.HexColor("#16a34a"), "medium": colors.HexColor("#d97706"), "high": colors.HexColor("#dc2626")}


def generate_at_risk_pdf(rows: list[dict]) -> bytes:
    """rows: lista de dicts con code, full_name, risk_level, probability, grade_average, attendance_rate."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("<b>UNSCH — DETECSER</b>", styles["Title"]))
    elements.append(Paragraph("Reporte de Estudiantes en Riesgo de Deserción", styles["Heading2"]))
    elements.append(Paragraph(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles["Normal"]))
    elements.append(Spacer(1, 0.6 * cm))

    header = ["Código", "Nombre", "Nivel", "Prob.", "Promedio", "Asistencia"]
    data = [header]
    for r in rows:
        data.append([
            r["code"], r["full_name"], r["risk_level"].upper(),
            f"{r['probability'] * 100:.1f}%", f"{r['grade_average']:.1f}",
            f"{r['attendance_rate'] * 100:.1f}%",
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(table)

    doc.build(elements)
    return buffer.getvalue()
