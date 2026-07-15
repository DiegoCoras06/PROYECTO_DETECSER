from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require
from app.enums import UserRole
from app.models import Attendance, Course, Grade, User
from app.risk_engine import recalculate_risk_background
from app.schemas import AttendanceBulkCreate, AttendanceOut, GradeOut, GradeUpdate

router = APIRouter(prefix="/tracking", tags=["tracking"])


async def _assert_teacher_owns_course(db: AsyncSession, current_user: User, course_id: int) -> Course:
    course = await db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Curso no encontrado")
    if current_user.role == UserRole.TEACHER and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Solo puede editar sus propios cursos")
    return course


@router.post("/attendance", response_model=list[AttendanceOut], status_code=201)
async def register_attendance(
    payload: AttendanceBulkCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require(UserRole.TEACHER, UserRole.ADMIN)),
):
    await _assert_teacher_owns_course(db, current_user, payload.course_id)

    saved: list[Attendance] = []
    for item in payload.records:
        existing = await db.execute(
            select(Attendance).where(
                Attendance.student_id == item.student_id,
                Attendance.course_id == payload.course_id,
                Attendance.date == payload.date,
            )
        )
        record = existing.scalar_one_or_none()
        if record:
            record.status = item.status
        else:
            record = Attendance(
                student_id=item.student_id, course_id=payload.course_id,
                date=payload.date, status=item.status, recorded_by=current_user.id,
            )
            db.add(record)
        saved.append(record)

    await db.commit()
    for record in saved:
        await db.refresh(record)
        background_tasks.add_task(recalculate_risk_background, record.student_id)

    return saved


@router.get("/attendance", response_model=list[AttendanceOut])
async def get_attendance(
    course_id: int,
    date_filter: date | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require(UserRole.TEACHER, UserRole.ADMIN)),
):
    await _assert_teacher_owns_course(db, current_user, course_id)
    stmt = select(Attendance).where(Attendance.course_id == course_id)
    if date_filter:
        stmt = stmt.where(Attendance.date == date_filter)
    result = await db.execute(stmt.order_by(Attendance.date.desc()))
    return result.scalars().all()


@router.get("/grades/{student_id}/{course_id}", response_model=GradeOut)
async def get_grade(
    student_id: int,
    course_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require(UserRole.TEACHER, UserRole.ADMIN)),
):
    await _assert_teacher_owns_course(db, current_user, course_id)
    result = await db.execute(
        select(Grade).where(Grade.student_id == student_id, Grade.course_id == course_id)
    )
    grade = result.scalar_one_or_none()
    if not grade:
        grade = Grade(student_id=student_id, course_id=course_id)
        db.add(grade)
        await db.commit()
        await db.refresh(grade)
    return grade


@router.put("/grades/{student_id}/{course_id}", response_model=GradeOut)
async def update_grade(
    student_id: int,
    course_id: int,
    payload: GradeUpdate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require(UserRole.TEACHER, UserRole.ADMIN)),
):
    await _assert_teacher_owns_course(db, current_user, course_id)
    result = await db.execute(
        select(Grade).where(Grade.student_id == student_id, Grade.course_id == course_id)
    )
    grade = result.scalar_one_or_none()
    if not grade:
        grade = Grade(student_id=student_id, course_id=course_id)
        db.add(grade)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(grade, field, value)
    grade.recorded_by = current_user.id
    grade.compute_average()  # RN: promedio = p1*30% + p2*30% + final*40%

    await db.commit()
    await db.refresh(grade)
    background_tasks.add_task(recalculate_risk_background, student_id)
    return grade
