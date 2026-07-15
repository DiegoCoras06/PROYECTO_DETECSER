from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import aliased
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user, require
from app.enums import UserRole
from app.models import Attendance, AttendanceStatus, Grade, RiskPrediction, Student, User
from app.schemas import AttendanceOut, GradeOut, StudentHistoryOut, StudentOut

router = APIRouter(prefix="/students", tags=["students"])


def _check_own_or_staff(current_user: User, student: Student) -> None:
    if current_user.role == UserRole.STUDENT and student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Solo puede ver su propia información")


async def _build_student_out_bulk(
    db: AsyncSession, students: list[Student]
) -> list[StudentOut]:
    """
    Construye StudentOut para una lista de estudiantes en 2 queries planas,
    sin N+1 (antes era 2 queries por estudiante).
    """
    if not students:
        return []

    ids = [s.id for s in students]
    user_ids = [s.user_id for s in students]

    # Query 1: todos los usuarios de una vez
    users_result = await db.execute(select(User).where(User.id.in_(user_ids)))
    user_map: dict[int, User] = {u.id: u for u in users_result.scalars().all()}

    # Query 2: última predicción de riesgo por estudiante usando subquery
    # Aprovecha el índice ix_riskpred_student_predicted
    latest_sub = (
        select(
            RiskPrediction.student_id,
            func.max(RiskPrediction.predicted_at).label("max_dt"),
        )
        .where(RiskPrediction.student_id.in_(ids))
        .group_by(RiskPrediction.student_id)
        .subquery()
    )
    risk_result = await db.execute(
        select(RiskPrediction.student_id, RiskPrediction.risk_level)
        .join(
            latest_sub,
            (RiskPrediction.student_id == latest_sub.c.student_id)
            & (RiskPrediction.predicted_at == latest_sub.c.max_dt),
        )
    )
    risk_map: dict[int, str] = {sid: lvl for sid, lvl in risk_result.all()}

    out = []
    for s in students:
        u = user_map.get(s.user_id)
        out.append(StudentOut(
            id=s.id, user_id=s.user_id, code=s.code,
            school_name=s.school_name, admission_year=s.admission_year,
            current_cycle=s.current_cycle, dni=s.dni, phone=s.phone,
            full_name=u.full_name if u else None,
            email=u.email if u else None,
            latest_risk_level=risk_map.get(s.id),
        ))
    return out


async def _to_student_out(db: AsyncSession, student: Student) -> StudentOut:
    """Versión single — reutiliza la versión bulk con lista de 1 elemento."""
    results = await _build_student_out_bulk(db, [student])
    return results[0]


@router.get("", response_model=list[StudentOut])
async def list_students(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    result = await db.execute(select(Student).order_by(Student.code))
    students = result.scalars().all()
    # 2 queries totales en lugar de 2 × N (N+1 eliminado)
    return await _build_student_out_bulk(db, list(students))


@router.get("/{student_id}", response_model=StudentOut)
async def get_student(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = await db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")
    _check_own_or_staff(current_user, student)
    return await _to_student_out(db, student)


@router.get("/{student_id}/history", response_model=StudentHistoryOut)
async def get_student_history(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = await db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")
    _check_own_or_staff(current_user, student)

    # Ambas queries aprovechan los índices ix_attendance_student_date e ix_grade_student_id
    att_result = await db.execute(
        select(Attendance)
        .where(Attendance.student_id == student_id)
        .order_by(Attendance.date.desc())
    )
    attendance = att_result.scalars().all()

    grades_result = await db.execute(
        select(Grade).where(Grade.student_id == student_id)
    )
    grades = grades_result.scalars().all()

    total = len(attendance)
    present = sum(1 for a in attendance if a.status == AttendanceStatus.PRESENT)
    attendance_rate = round(present / total, 4) if total else 0.0

    return StudentHistoryOut(
        student=await _to_student_out(db, student),
        attendance=[AttendanceOut.model_validate(a) for a in attendance],
        grades=[GradeOut.model_validate(g) for g in grades],
        attendance_rate=attendance_rate,
    )
