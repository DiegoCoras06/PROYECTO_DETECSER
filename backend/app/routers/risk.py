from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user, require
from app.enums import UserRole
from app.models import RiskPrediction, Student, User
from app.risk_engine import calculate_risk
from app.schemas import RiskPredictionOut

router = APIRouter(prefix="/risk", tags=["risk"])


@router.post("/calculate/{student_id}", response_model=RiskPredictionOut, status_code=201)
async def calculate(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    student = await db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")
    return await calculate_risk(db, student_id)


@router.get("/predictions/{student_id}", response_model=list[RiskPredictionOut])
async def predictions(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = await db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")
    if current_user.role == UserRole.STUDENT and student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Solo puede ver su propio historial")

    result = await db.execute(
        select(RiskPrediction)
        .where(RiskPrediction.student_id == student_id)
        .order_by(RiskPrediction.predicted_at.desc())
    )
    return result.scalars().all()
