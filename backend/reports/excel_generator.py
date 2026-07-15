"""Genera el reporte Excel de estudiantes en riesgo con openpyxl (RF-09)."""
import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)


def generate_at_risk_excel(rows: list[dict]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Estudiantes en riesgo"

    headers = ["Código", "Nombre", "Nivel de riesgo", "Probabilidad", "Promedio", "Asistencia"]
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for r in rows:
        ws.append([
            r["code"], r["full_name"], r["risk_level"], round(r["probability"], 4),
            r["grade_average"], round(r["attendance_rate"], 4),
        ])

    for col in ws.columns:
        max_len = max(len(str(c.value)) for c in col if c.value is not None) if col else 10
        ws.column_dimensions[col[0].column_letter].width = max(12, max_len + 2)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
