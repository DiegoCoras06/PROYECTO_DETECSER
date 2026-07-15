from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user, require
from app.enums import UserRole
from app.models import Course, Enrollment, Student, User
from app.schemas import CourseCreate, CourseOut, EnrollRequest

router = APIRouter(prefix="/courses", tags=["courses"])


async def _courses_to_out(db: AsyncSession, courses: list[Course]) -> list[CourseOut]:
    """
    Resuelve los nombres de docentes en 1 query plana (IN) en lugar de
    un db.get(User) por curso (N+1 eliminado).
    """
    if not courses:
        return []

    teacher_ids = list({c.teacher_id for c in courses if c.teacher_id})

    teacher_map: dict[int, str] = {}
    if teacher_ids:
        result = await db.execute(
            select(User.id, User.full_name).where(User.id.in_(teacher_ids))
        )
        teacher_map = {uid: name for uid, name in result.all()}

    return [
        CourseOut(
            id=c.id, code=c.code, name=c.name, credits=c.credits,
            semester=c.semester, teacher_id=c.teacher_id,
            teacher_name=teacher_map.get(c.teacher_id) if c.teacher_id else None,
            is_active=c.is_active,
        )
        for c in courses
    ]


@router.get("", response_model=list[CourseOut])
async def list_courses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Course)
    if current_user.role == UserRole.TEACHER:
        stmt = stmt.where(Course.teacher_id == current_user.id)
    result = await db.execute(stmt.order_by(Course.name))
    courses = result.scalars().all()
    # 2 queries totales (cursos + docentes) en lugar de 1 + N
    return await _courses_to_out(db, list(courses))


@router.post("", response_model=CourseOut, status_code=201)
async def create_course(
    payload: CourseCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN, UserRole.TEACHER)),
):
    existing = await db.execute(select(Course).where(Course.code == payload.code))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="El código de curso ya existe")

    course = Course(**payload.model_dump())
    db.add(course)
    await db.commit()
    await db.refresh(course)
    results = await _courses_to_out(db, [course])
    return results[0]


@router.post("/{course_id}/enroll", status_code=201)
async def enroll_student(
    course_id: int,
    payload: EnrollRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN)),
):
    course = await db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Curso no encontrado")

    student = await db.get(Student, payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Estudiante no encontrado")

    existing = await db.execute(
        select(Enrollment).where(
            Enrollment.student_id == payload.student_id,
            Enrollment.course_id == course_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="El estudiante ya está matriculado")

    db.add(Enrollment(student_id=payload.student_id, course_id=course_id))
    await db.commit()
    return {"detail": "Matrícula registrada"}
