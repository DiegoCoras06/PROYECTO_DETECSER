"""
Pruebas de integración — Seguimiento (Asistencia y Calificaciones)
Cubre (plan §6 PT-RN-01/02, §7 PT-SEG-01/02/03):
  - PT-SEG-01: registro masivo de asistencias (lista de estudiantes)
  - PT-SEG-02: actualizar asistencia existente en misma fecha (idempotente)
  - PT-SEG-03: actualizar calificaciones y verificar promedio
  - PT-RN-01: promedio correcto con 3 notas (p1*30% + p2*30% + final*40%)
  - PT-RN-02: promedio nulo con notas incompletas
  - RBAC: solo admin/docente puede registrar
  - Docente solo puede editar sus propios cursos
  - 404 en curso/estudiante inexistente
"""
import pytest
from datetime import date
from unittest.mock import patch
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Course, User
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


# ── Parche global para este módulo ────────────────────────────────────────────
# recalculate_risk_background abre su propia conexión a PostgreSQL real.
# En tests usamos SQLite en memoria, así que lo neutralizamos.
@pytest.fixture(autouse=True)
def patch_background_risk():
    async def _noop(student_id: int) -> None:
        pass

    with patch("app.routers.tracking.recalculate_risk_background", side_effect=_noop):
        yield


# ── Fixtures auxiliares ───────────────────────────────────────────────────────
async def _crear_curso(
    db: AsyncSession,
    code: str,
    teacher_id: int | None = None,
) -> Course:
    c = Course(code=code, name=f"Curso {code}", credits=4,
               semester="2026-I", teacher_id=teacher_id)
    db.add(c)
    await db.commit()
    await db.refresh(c)
    return c


# ── Asistencias ───────────────────────────────────────────────────────────────
class TestAttendance:

    async def test_registro_masivo_por_admin(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-SEG-01: admin registra asistencias para múltiples estudiantes."""
        _, student = student_user
        course = await _crear_curso(db_session, "ATT001", admin_user.id)

        resp = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(admin_user),
            json={
                "course_id": course.id,
                "date": "2026-07-10",
                "records": [{"student_id": student.id, "status": "present"}],
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert len(data) == 1
        assert data[0]["status"] == "present"
        assert data[0]["student_id"] == student.id
        assert data[0]["course_id"] == course.id

    async def test_registro_masivo_5_estudiantes(
        self, client: AsyncClient, admin_user: User,
        db_session: AsyncSession
    ):
        """PT-SEG-01: registro de 5 estudiantes en una sola llamada."""
        from app.auth.utils import hash_password
        from app.enums import UserRole
        from app.models import Student

        course = await _crear_curso(db_session, "ATT002", admin_user.id)

        # Crear 5 estudiantes
        student_ids = []
        for i in range(5):
            u = User(
                email=f"mass_est{i}@test.pe",
                hashed_password=hash_password("p"),
                full_name=f"Est {i}",
                role=UserRole.STUDENT,
            )
            db_session.add(u)
            await db_session.flush()
            s = Student(user_id=u.id, code=f"EST_M{i:03d}",
                        school_name="Test", admission_year=2024, current_cycle=1)
            db_session.add(s)
            await db_session.flush()
            student_ids.append(s.id)
        await db_session.commit()

        statuses = ["present", "absent", "present", "late", "present"]
        records = [{"student_id": sid, "status": st}
                   for sid, st in zip(student_ids, statuses)]

        resp = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(admin_user),
            json={"course_id": course.id, "date": "2026-07-11", "records": records},
        )
        assert resp.status_code == 201
        assert len(resp.json()) == 5

    async def test_actualizar_asistencia_misma_fecha_es_idempotente(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-SEG-02: registrar asistencia dos veces en la misma fecha actualiza en lugar de duplicar."""
        _, student = student_user
        course = await _crear_curso(db_session, "ATT003", admin_user.id)
        payload = {
            "course_id": course.id,
            "date": "2026-07-12",
            "records": [{"student_id": student.id, "status": "present"}],
        }

        # Primera vez: present
        resp1 = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(admin_user),
            json=payload,
        )
        assert resp1.status_code == 201

        # Segunda vez: cambia a absent
        payload["records"][0]["status"] = "absent"
        resp2 = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(admin_user),
            json=payload,
        )
        assert resp2.status_code == 201
        assert resp2.json()[0]["status"] == "absent"

        # Verificar que en BD solo haya 1 registro (no duplicado)
        from sqlalchemy import select, func
        from app.models import Attendance
        count = (
            await db_session.execute(
                select(func.count()).where(
                    Attendance.student_id == student.id,
                    Attendance.course_id == course.id,
                )
            )
        ).scalar_one()
        assert count == 1

    async def test_docente_registra_en_su_propio_curso(
        self, client: AsyncClient, teacher_user: User,
        student_user, db_session: AsyncSession
    ):
        """Docente puede registrar asistencia en su propio curso."""
        _, student = student_user
        course = await _crear_curso(db_session, "ATT004", teacher_user.id)

        resp = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(teacher_user),
            json={
                "course_id": course.id,
                "date": "2026-07-13",
                "records": [{"student_id": student.id, "status": "late"}],
            },
        )
        assert resp.status_code == 201

    async def test_docente_no_puede_registrar_en_curso_ajeno(
        self, client: AsyncClient, teacher_user: User, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-RBAC-03: docente no puede editar curso de otro docente."""
        _, student = student_user
        # Curso asignado al admin, no al teacher
        course = await _crear_curso(db_session, "ATT005", admin_user.id)

        resp = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(teacher_user),
            json={
                "course_id": course.id,
                "date": "2026-07-14",
                "records": [{"student_id": student.id, "status": "present"}],
            },
        )
        assert resp.status_code == 403

    async def test_estudiante_no_puede_registrar_asistencia(
        self, client: AsyncClient, student_user, db_session: AsyncSession,
        admin_user: User
    ):
        user, student = student_user
        course = await _crear_curso(db_session, "ATT006", admin_user.id)

        resp = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(user),
            json={
                "course_id": course.id,
                "date": "2026-07-15",
                "records": [{"student_id": student.id, "status": "present"}],
            },
        )
        assert resp.status_code == 403

    async def test_curso_inexistente_devuelve_404(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        _, student = student_user
        resp = await client.post(
            "/api/v1/tracking/attendance",
            headers=auth_header(admin_user),
            json={
                "course_id": 99999,
                "date": "2026-07-16",
                "records": [{"student_id": student.id, "status": "present"}],
            },
        )
        assert resp.status_code == 404

    async def test_obtener_asistencias_por_curso(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """GET /tracking/attendance?course_id= devuelve registros del curso."""
        _, student = student_user
        course = await _crear_curso(db_session, "ATT007", admin_user.id)

        # Registrar dos fechas
        for d in ["2026-07-17", "2026-07-18"]:
            await client.post(
                "/api/v1/tracking/attendance",
                headers=auth_header(admin_user),
                json={
                    "course_id": course.id,
                    "date": d,
                    "records": [{"student_id": student.id, "status": "present"}],
                },
            )

        resp = await client.get(
            f"/api/v1/tracking/attendance?course_id={course.id}",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    async def test_filtrar_asistencias_por_fecha(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """GET /tracking/attendance?course_id=&date_filter= filtra por fecha exacta."""
        _, student = student_user
        course = await _crear_curso(db_session, "ATT008", admin_user.id)

        for d in ["2026-07-19", "2026-07-20"]:
            await client.post(
                "/api/v1/tracking/attendance",
                headers=auth_header(admin_user),
                json={
                    "course_id": course.id,
                    "date": d,
                    "records": [{"student_id": student.id, "status": "present"}],
                },
            )

        resp = await client.get(
            f"/api/v1/tracking/attendance?course_id={course.id}&date_filter=2026-07-19",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["date"] == "2026-07-19"


# ── Calificaciones ────────────────────────────────────────────────────────────
class TestGrades:

    async def test_obtener_nota_inexistente_crea_registro_en_blanco(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """GET a una nota no existente la crea con nulls en lugar de 404."""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD001", admin_user.id)

        resp = await client.get(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["partial1"] is None
        assert data["partial2"] is None
        assert data["final_exam"] is None
        assert data["average"] is None

    async def test_actualizar_las_tres_notas_calcula_promedio(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-RN-01: promedio = p1×0.3 + p2×0.3 + final×0.4"""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD002", admin_user.id)

        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
            json={"partial1": 14.0, "partial2": 12.0, "final_exam": 15.0},
        )
        assert resp.status_code == 200
        data = resp.json()
        # 14×0.3 + 12×0.3 + 15×0.4 = 4.2 + 3.6 + 6.0 = 13.8
        assert data["average"] == pytest.approx(13.8, abs=0.01)
        assert data["is_approved"] is True

    async def test_nota_aprobatoria_y_desaprobatoria(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """is_approved = True si average >= 11, False en caso contrario."""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD003", admin_user.id)

        # Nota baja (desaprobado)
        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
            json={"partial1": 6.0, "partial2": 5.0, "final_exam": 4.0},
        )
        assert resp.status_code == 200
        data = resp.json()
        # 6×0.3 + 5×0.3 + 4×0.4 = 1.8 + 1.5 + 1.6 = 4.9
        assert data["average"] == pytest.approx(4.9, abs=0.01)
        assert data["is_approved"] is False

    async def test_notas_incompletas_average_nulo(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-RN-02: con solo partial1, average debe ser null."""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD004", admin_user.id)

        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
            json={"partial1": 14.0},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["average"] is None
        assert data["is_approved"] is None

    async def test_actualizar_nota_parcialmente(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """Actualizar solo partial2 sin borrar partial1 previo."""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD005", admin_user.id)

        # Primera llamada: solo partial1
        await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
            json={"partial1": 16.0},
        )
        # Segunda llamada: agrega partial2
        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
            json={"partial2": 14.0},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["partial2"] == 14.0
        # Sin final_exam aún → average nulo
        assert data["average"] is None

    async def test_docente_no_puede_editar_curso_ajeno(
        self, client: AsyncClient, teacher_user: User, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """Docente B no puede editar notas del curso de docente A."""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD006", admin_user.id)

        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(teacher_user),
            json={"partial1": 12.0},
        )
        assert resp.status_code == 403

    async def test_estudiante_no_puede_editar_notas(
        self, client: AsyncClient, student_user, db_session: AsyncSession,
        admin_user: User
    ):
        user, student = student_user
        course = await _crear_curso(db_session, "GRD007", admin_user.id)

        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(user),
            json={"partial1": 20.0},
        )
        assert resp.status_code == 403

    async def test_nota_exactamente_en_limite_aprobatorio(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """Promedio de exactamente 11.0 → is_approved = True."""
        _, student = student_user
        course = await _crear_curso(db_session, "GRD008", admin_user.id)

        # p1=11, p2=11, final=11 → 11×0.3+11×0.3+11×0.4 = 11
        resp = await client.put(
            f"/api/v1/tracking/grades/{student.id}/{course.id}",
            headers=auth_header(admin_user),
            json={"partial1": 11.0, "partial2": 11.0, "final_exam": 11.0},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["average"] == pytest.approx(11.0, abs=0.01)
        assert data["is_approved"] is True
