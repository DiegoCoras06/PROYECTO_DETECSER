from sqlalchemy import func, select
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require
from app.enums import UserRole
from app.models import Alert, Course, RiskPrediction, Student, User
from app.routers.alerts import _load_alerts_with_names
from app.schemas import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def summary(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    # ── Conteos simples: 3 queries con COUNT, sin traer filas ─────────────
    total_students = (await db.execute(select(func.count(Student.id)))).scalar_one()
    total_courses  = (await db.execute(select(func.count(Course.id)))).scalar_one()
    active_alerts  = (
        await db.execute(
            select(func.count(Alert.id)).where(Alert.is_managed.is_(False))
        )
    ).scalar_one()

    # ── Distribución por nivel: última predicción por estudiante ──────────
    # Subquery usa el índice compuesto ix_riskpred_student_predicted
    latest_sub = (
        select(
            RiskPrediction.student_id,
            func.max(RiskPrediction.predicted_at).label("max_dt"),
        )
        .group_by(RiskPrediction.student_id)
        .subquery()
    )
    dist_result = await db.execute(
        select(RiskPrediction.risk_level, func.count().label("cnt"))
        .join(
            latest_sub,
            (RiskPrediction.student_id == latest_sub.c.student_id)
            & (RiskPrediction.predicted_at == latest_sub.c.max_dt),
        )
        .group_by(RiskPrediction.risk_level)
    )
    distribution: dict[str, int] = {"low": 0, "medium": 0, "high": 0}
    for level, count in dist_result.all():
        distribution[level] = count

    # ── 5 alertas recientes con nombres — 3 queries planas sin N+1 ────────
    recent_stmt = select(Alert).order_by(Alert.created_at.desc()).limit(5)
    recent_alerts = await _load_alerts_with_names(db, recent_stmt)

    return DashboardSummary(
        total_students=total_students,
        total_courses=total_courses,
        active_alerts=active_alerts,
        risk_distribution=distribution,
        recent_alerts=recent_alerts,
    )
