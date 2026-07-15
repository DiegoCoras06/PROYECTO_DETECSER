from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require
from app.enums import RiskLevel, UserRole
from app.models import Alert, Student, User
from app.schemas import AlertManage, AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


def _alert_to_out(alert: Alert, student_name: str | None) -> AlertOut:
    """Construye AlertOut sin queries adicionales — el nombre ya viene del JOIN."""
    return AlertOut(
        id=alert.id,
        student_id=alert.student_id,
        student_name=student_name,
        risk_level=alert.risk_level,
        message=alert.message,
        score=alert.score,
        reason=alert.reason,
        recommendation=alert.recommendation,
        is_managed=alert.is_managed,
        observation=alert.observation,
        created_at=alert.created_at,
    )


async def _load_alerts_with_names(
    db: AsyncSession,
    stmt,
) -> list[AlertOut]:
    """
    Ejecuta la query de alertas y resuelve los nombres en 1 query extra plana,
    sin N+1 (antes era 2 db.get() por alerta).
    """
    result = await db.execute(stmt)
    alerts: list[Alert] = result.scalars().all()

    if not alerts:
        return []

    # Obtener student_ids únicos y resolver en una sola query
    student_ids = list({a.student_id for a in alerts})
    students_result = await db.execute(
        select(Student.id, Student.user_id).where(Student.id.in_(student_ids))
    )
    student_rows = students_result.all()
    student_user_map: dict[int, int] = {sid: uid for sid, uid in student_rows}

    user_ids = list(set(student_user_map.values()))
    users_result = await db.execute(
        select(User.id, User.full_name).where(User.id.in_(user_ids))
    )
    user_name_map: dict[int, str] = {uid: name for uid, name in users_result.all()}

    out = []
    for alert in alerts:
        uid = student_user_map.get(alert.student_id)
        name = user_name_map.get(uid) if uid else None
        out.append(_alert_to_out(alert, name))
    return out


# Función pública usada por dashboard.py — mantiene la firma original
async def _to_alert_out(db: AsyncSession, alert: Alert) -> AlertOut:
    results = await _load_alerts_with_names(db, select(Alert).where(Alert.id == alert.id))
    return results[0] if results else _alert_to_out(alert, None)


@router.get("", response_model=list[AlertOut])
async def list_alerts(
    is_managed: bool | None = None,
    risk_level: RiskLevel | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    stmt = select(Alert)
    if is_managed is not None:
        stmt = stmt.where(Alert.is_managed == is_managed)
    if risk_level is not None:
        stmt = stmt.where(Alert.risk_level == risk_level)
    stmt = stmt.order_by(Alert.created_at.desc())

    # 3 queries planas en total (Alert + Student + User) en lugar de 2×N
    return await _load_alerts_with_names(db, stmt)


@router.patch("/{alert_id}/manage", response_model=AlertOut)
async def manage_alert(
    alert_id: int,
    payload: AlertManage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    alert = await db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")

    alert.is_managed = True
    alert.observation = payload.observation
    alert.managed_by = current_user.id
    alert.managed_at = datetime.utcnow()

    await db.commit()
    await db.refresh(alert)
    return await _to_alert_out(db, alert)
