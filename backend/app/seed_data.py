"""Carga datos de prueba con 4 perfiles de riesgo realistas.

Perfiles:
  - bueno      → riesgo BAJO   (score 5–25)
  - promedio   → riesgo MEDIO  (score 30–55)
  - risky      → riesgo ALTO   (score 60–79)
  - critico    → riesgo CRÍTICO (score 80–95)

Uso:
    python -m app.seed_data
"""
import asyncio
import random
from datetime import date, timedelta

from app.auth.utils import hash_password
from app.database import AsyncSessionLocal, engine, Base
from app.enums import AttendanceStatus, RiskLevel, UserRole
from app.models import Alert, Attendance, Course, Enrollment, Grade, RiskPrediction, Student, User

random.seed(42)

# ── Perfiles de estudiante ──────────────────────────────────────────────────
PROFILES = ["bueno", "promedio", "risky", "critico"]

STUDENT_DATA = [
    # (nombre,                       perfil)
    ("Ana Quispe Mamani",            "bueno"),
    ("Luis Huamán Torres",           "promedio"),
    ("Rosa Ccaico Flores",           "risky"),
    ("Jhonatan Palomino Cárdenas",   "critico"),
    ("María Curi Rojas",             "bueno"),
    ("Carlos Ñahui Gómez",           "promedio"),
    ("Elena Vargas Peña",            "risky"),
    ("Diego Cárdenas Solís",         "critico"),
    ("Sofía Ramos Ochoa",            "bueno"),
    ("Miguel Ttito Salazar",         "promedio"),
]

# ── Configuración por perfil ────────────────────────────────────────────────
PROFILE_CONFIG = {
    "bueno": {
        "attendance_weights": [0.92, 0.05, 0.03],   # presente / tardanza / ausente
        "grade_range": (14.0, 19.5),
        "risk_level": RiskLevel.LOW,
        "score_range": (5, 25),
        "probability_range": (0.04, 0.25),
        "reason": "Buen rendimiento académico y asistencia adecuada ({att}%)",
        "recommendation": "Mantener seguimiento académico regular",
        "message": "Riesgo bajo detectado. Estudiante con buen rendimiento general.",
    },
    "promedio": {
        "attendance_weights": [0.75, 0.10, 0.15],
        "grade_range": (10.5, 14.5),
        "risk_level": RiskLevel.MEDIUM,
        "score_range": (30, 55),
        "probability_range": (0.30, 0.55),
        "reason": "Descenso en rendimiento académico y asistencia del {att}%",
        "recommendation": "Realizar seguimiento preventivo y reforzamiento académico",
        "message": "Riesgo medio de deserción detectado. Se recomienda seguimiento cercano.",
    },
    "risky": {
        "attendance_weights": [0.55, 0.10, 0.35],
        "grade_range": (6.0, 11.0),
        "risk_level": RiskLevel.HIGH,
        "score_range": (60, 79),
        "probability_range": (0.60, 0.75),
        "reason": "Baja asistencia ({att}%) y cursos desaprobados",
        "recommendation": "Contactar al estudiante para intervención académica urgente",
        "message": "Riesgo alto de deserción detectado. Se recomienda intervención inmediata.",
    },
    "critico": {
        "attendance_weights": [0.38, 0.07, 0.55],
        "grade_range": (2.0, 7.5),
        "risk_level": RiskLevel.HIGH,
        "score_range": (80, 95),
        "probability_range": (0.78, 0.95),
        "reason": "Asistencia crítica ({att}%) y bajo rendimiento académico generalizado",
        "recommendation": "Derivar a tutoría académica urgente y contactar a la familia",
        "message": "Riesgo alto de deserción detectado. Se recomienda intervención inmediata.",
    },
}

MODEL_VERSION = "rf-v1.0.0"
FEATURE_NAMES = ["attendance_rate", "grade_average", "failed_courses", "absent_streak", "task_completion"]


def _fake_importances() -> dict:
    vals = [random.uniform(0.1, 0.5) for _ in FEATURE_NAMES]
    total = sum(vals)
    return {k: round(v / total, 4) for k, v in zip(FEATURE_NAMES, vals)}


async def seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:

        # ── Usuarios base ─────────────────────────────────────────────────
        admin = User(
            email="admin@unsch.edu.pe",
            hashed_password=hash_password("Admin2026!"),
            full_name="Administrador DETECSER",
            role=UserRole.ADMIN,
        )
        teacher = User(
            email="docente@unsch.edu.pe",
            hashed_password=hash_password("Docente2026!"),
            full_name="Prof. Walter Espinoza",
            role=UserRole.TEACHER,
        )
        db.add_all([admin, teacher])
        await db.flush()

        # ── Cursos ────────────────────────────────────────────────────────
        courses = [
            Course(code="IS-301", name="Ingeniería de Software",  credits=4, semester="2026-I", teacher_id=teacher.id),
            Course(code="BD-201", name="Base de Datos",           credits=4, semester="2026-I", teacher_id=teacher.id),
            Course(code="ML-401", name="Aprendizaje Automático",  credits=3, semester="2026-I", teacher_id=teacher.id),
        ]
        db.add_all(courses)
        await db.flush()

        # ── Estudiante demo con credenciales fijas ────────────────────────
        demo_user = User(
            email="estudiante@unsch.edu.pe",
            hashed_password=hash_password("Est2026!"),
            full_name="Katherine Huayta Bautista",
            role=UserRole.STUDENT,
        )
        db.add(demo_user)
        await db.flush()
        demo_student = Student(
            user_id=demo_user.id, code="EST20260001",
            school_name="Ingeniería de Sistemas",
            admission_year=2022, current_cycle=7,
            dni="45678912", phone="966111222",
        )
        db.add(demo_student)
        await db.flush()

        students: list[tuple[Student, str]] = [(demo_student, "bueno")]

        # ── Resto de estudiantes ──────────────────────────────────────────
        for i, (name, profile) in enumerate(STUDENT_DATA, start=2):
            u = User(
                email=f"estudiante{i}@unsch.edu.pe",
                hashed_password=hash_password("Est2026!"),
                full_name=name,
                role=UserRole.STUDENT,
            )
            db.add(u)
            await db.flush()
            s = Student(
                user_id=u.id,
                code=f"EST2026{i:04d}",
                school_name="Ingeniería de Sistemas",
                admission_year=random.choice([2021, 2022, 2023]),
                current_cycle=random.randint(2, 9),
                dni=str(40000000 + i),
                phone=f"9661{i:05d}",
            )
            db.add(s)
            await db.flush()
            students.append((s, profile))

        # ── Asistencia, notas, predicciones y alertas por estudiante ──────
        today = date.today()
        total_classes = 20

        for student, profile in students:
            cfg = PROFILE_CONFIG[profile]
            att_weights = cfg["attendance_weights"]

            # Contadores para calcular features reales
            present_count = 0
            absent_streak = 0
            current_streak = 0
            failed_courses_count = 0
            grades_registered = 0

            for c in courses:
                db.add(Enrollment(student_id=student.id, course_id=c.id))

                # Asistencias
                statuses = []
                for day_offset in range(total_classes):
                    status = random.choices(
                        [AttendanceStatus.PRESENT, AttendanceStatus.LATE, AttendanceStatus.ABSENT],
                        weights=att_weights,
                    )[0]
                    statuses.append(status)
                    db.add(Attendance(
                        student_id=student.id,
                        course_id=c.id,
                        date=today - timedelta(days=(total_classes - day_offset) * 2),
                        status=status,
                        recorded_by=teacher.id,
                    ))
                    if status == AttendanceStatus.PRESENT:
                        present_count += 1

                # Racha de ausencias recientes (últimas clases)
                streak = 0
                for s in reversed(statuses):
                    if s == AttendanceStatus.ABSENT:
                        streak += 1
                    else:
                        break
                current_streak = max(current_streak, streak)

                # Notas
                lo, hi = cfg["grade_range"]
                p1 = round(random.uniform(lo, hi), 1)
                p2 = round(random.uniform(lo, hi), 1)
                fx = round(random.uniform(lo, hi), 1)
                grade = Grade(
                    student_id=student.id, course_id=c.id,
                    partial1=p1, partial2=p2, final_exam=fx,
                    recorded_by=teacher.id,
                )
                grade.compute_average()
                db.add(grade)
                grades_registered += 1
                if grade.is_approved is False:
                    failed_courses_count += 1

            # ── Features reales calculados ────────────────────────────────
            total_att = total_classes * len(courses)
            att_rate = round(present_count / total_att, 4)
            task_completion = round(grades_registered / len(courses), 4)
            lo_p, hi_p = cfg["probability_range"]
            probability = round(random.uniform(lo_p, hi_p), 4)
            score = random.randint(*cfg["score_range"])

            # ── RiskPrediction ────────────────────────────────────────────
            # grade_average estimado del centro del rango
            grade_avg = round((cfg["grade_range"][0] + cfg["grade_range"][1]) / 2, 2)
            prediction = RiskPrediction(
                student_id=student.id,
                probability=probability,
                risk_level=cfg["risk_level"],
                attendance_rate=att_rate,
                grade_average=grade_avg,
                failed_courses=failed_courses_count,
                feature_importances=_fake_importances(),
                model_version=MODEL_VERSION,
            )
            db.add(prediction)

            # Actualiza latest_risk_level implícitamente (la UI lo lee de la última predicción)

            # ── Alert (solo para medio, alto y crítico) ───────────────────
            att_pct = round(att_rate * 100, 1)
            reason = cfg["reason"].format(att=att_pct)
            recommendation = cfg["recommendation"]

            if profile in ("promedio", "risky", "critico"):
                alert = Alert(
                    student_id=student.id,
                    risk_level=cfg["risk_level"],
                    message=cfg["message"],
                    score=score,
                    reason=reason,
                    recommendation=recommendation,
                    is_managed=False,
                )
                db.add(alert)

        await db.commit()

        lines = [
            f"{'─'*60}",
            f"  Seed completo: {len(students)} estudiantes · {len(courses)} cursos",
            f"{'─'*60}",
            "  Credenciales de acceso:",
            "    Admin    → admin@unsch.edu.pe      / Admin2026!",
            "    Docente  → docente@unsch.edu.pe    / Docente2026!",
            "    Estud.   → estudiante@unsch.edu.pe / Est2026!",
            f"{'─'*60}",
            "  Perfiles de riesgo generados:",
            "    BAJO     → Ana Quispe, María Curi, Sofía Ramos (+ demo)",
            "    MEDIO    → Luis Huamán, Carlos Ñahui, Miguel Ttito",
            "    ALTO     → Rosa Ccaico, Elena Vargas",
            "    CRÍTICO  → Jhonatan Palomino, Diego Cárdenas",
            f"{'─'*60}",
        ]
        print("\n".join(lines))


if __name__ == "__main__":
    asyncio.run(seed())
