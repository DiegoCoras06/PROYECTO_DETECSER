from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require
from app.enums import UserRole
from app.models import RiskPrediction, Student, User
from reports.excel_generator import generate_at_risk_excel
from reports.pdf_generator import generate_at_risk_pdf

router = APIRouter(prefix="/reports", tags=["reports"])


async def _at_risk_rows(db: AsyncSession) -> list[dict]:
    latest_sub = (
        select(RiskPrediction.student_id, func.max(RiskPrediction.predicted_at).label("max_dt"))
        .group_by(RiskPrediction.student_id)
        .subquery()
    )
    result = await db.execute(
        select(RiskPrediction)
        .join(
            latest_sub,
            (RiskPrediction.student_id == latest_sub.c.student_id)
            & (RiskPrediction.predicted_at == latest_sub.c.max_dt),
        )
        .where(RiskPrediction.risk_level.in_(["medium", "high"]))
        .order_by(RiskPrediction.probability.desc())
    )
    predictions = result.scalars().all()

    rows = []
    for p in predictions:
        student = await db.get(Student, p.student_id)
        user = await db.get(User, student.user_id) if student else None
        rows.append({
            "code": student.code if student else "-",
            "full_name": user.full_name if user else "-",
            "risk_level": p.risk_level,
            "probability": p.probability,
            "grade_average": p.grade_average,
            "attendance_rate": p.attendance_rate,
        })
    return rows


@router.get("/at-risk")
async def report_at_risk(
    format: str = Query("pdf", pattern="^(pdf|xlsx)$"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    rows = await _at_risk_rows(db)
    if not rows:
        raise HTTPException(status_code=404, detail="No hay estudiantes en riesgo para reportar")

    if format == "pdf":
        content = generate_at_risk_pdf(rows)
        media_type = "application/pdf"
        filename = "reporte_estudiantes_riesgo.pdf"
    else:
        content = generate_at_risk_excel(rows)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = "reporte_estudiantes_riesgo.xlsx"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
