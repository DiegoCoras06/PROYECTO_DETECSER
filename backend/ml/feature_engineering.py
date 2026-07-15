"""Construye el vector de 5 features por estudiante a partir de la BD.

Features:
  1. attendance_rate   – % clases asistidas
  2. grade_average     – promedio ponderado de notas (0-20)
  3. failed_courses    – cursos con promedio < 11
  4. absent_streak     – inasistencias consecutivas más recientes
  5. task_completion   – % notas registradas vs cursos matriculados

Optimización: usa consultas SQL agregadas en lugar de cargar todos los
objetos ORM en memoria y procesarlos en Python. Esto reduce el número de
filas transferidas y delega los cálculos al motor de PostgreSQL.
"""
from sqlalchemy import case, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import AttendanceStatus
from app.models import Attendance, Enrollment, Grade

# Medianas de referencia para imputar cuando no hay datos suficientes
DEFAULT_MEDIANS: dict[str, float] = {
    "attendance_rate": 0.85,
    "grade_average": 13.0,
    "failed_courses": 0.0,
    "absent_streak": 0.0,
    "task_completion": 0.8,
}


async def build_features(db: AsyncSession, student_id: int) -> dict:

    # ── 1. Tasa de asistencia ─────────────────────────────────────────────
    # Una sola query con COUNT condicional — sin traer filas a Python
    att_agg = await db.execute(
        select(
            func.count().label("total"),
            func.count(
                case((Attendance.status == AttendanceStatus.PRESENT, 1))
            ).label("present"),
        ).where(Attendance.student_id == student_id)
    )
    att_row = att_agg.one()
    total_att: int = att_row.total or 0
    present_att: int = att_row.present or 0

    if total_att > 0:
        attendance_rate = round(present_att / total_att, 4)
    else:
        attendance_rate = DEFAULT_MEDIANS["attendance_rate"]

    # ── 2. Racha de ausencias recientes ──────────────────────────────────
    # Trae solo los estados ordenados desc — aprovecha el índice compuesto
    # ix_attendance_student_date y se detiene en cuanto rompe la racha
    if total_att > 0:
        streak_result = await db.execute(
            select(Attendance.status)
            .where(Attendance.student_id == student_id)
            .order_by(Attendance.date.desc())
        )
        streak = 0
        for (status,) in streak_result:
            if status == AttendanceStatus.ABSENT:
                streak += 1
            else:
                break
        absent_streak = float(streak)
    else:
        absent_streak = DEFAULT_MEDIANS["absent_streak"]

    # ── 3 + 4. Promedio de notas y cursos desaprobados ────────────────────
    # Una sola query agregada — sin traer todos los objetos Grade
    grade_agg = await db.execute(
        select(
            func.count().label("total_grades"),
            func.avg(Grade.average).label("avg_grade"),
            func.count(
                case((Grade.is_approved == False, 1))  # noqa: E712
            ).label("failed"),
        ).where(
            Grade.student_id == student_id,
            Grade.average.is_not(None),
        )
    )
    grade_row = grade_agg.one()
    total_grades: int = grade_row.total_grades or 0

    if total_grades > 0:
        grade_average = round(float(grade_row.avg_grade), 2)
        failed_courses = float(grade_row.failed or 0)
    else:
        grade_average = DEFAULT_MEDIANS["grade_average"]
        failed_courses = DEFAULT_MEDIANS["failed_courses"]

    # ── 5. Completitud de tareas (notas / matrículas) ─────────────────────
    total_enroll = (
        await db.execute(
            select(func.count()).where(Enrollment.student_id == student_id)
        )
    ).scalar_one()

    if total_enroll > 0:
        task_completion = round(total_grades / total_enroll, 4)
    else:
        task_completion = DEFAULT_MEDIANS["task_completion"]

    return {
        "attendance_rate": attendance_rate,
        "grade_average": grade_average,
        "failed_courses": failed_courses,
        "absent_streak": absent_streak,
        "task_completion": task_completion,
    }
