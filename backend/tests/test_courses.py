"""
Pruebas de integración — Cursos y Matrículas
Cubre (plan de pruebas §5 PT-RBAC-04, §6 PT-RN-03, §7 PT-SEG):
  - CRUD de cursos: crear, listar, código duplicado
  - RBAC: admin/docente pueden crear; estudiante no puede
  - Docente solo ve sus propios cursos
  - Matrícula: admin crea; doble matrícula rechazada (PT-RN-03)
  - Matrícula en curso/estudiante inexistente → 404
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Course, User
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


# ── Fixture: curso base ───────────────────────────────────────────────────────
async def _crear_curso(
    db: AsyncSession,
    code: str = "CS101",
    name: str = "Algoritmos",
    teacher_id: int | None = None,
) -> Course:
    course = Course(
        code=code,
        name=name,
        credits=4,
        semester="2026-I",
        teacher_id=teacher_id,
    )
    db.add(course)
    await db.commit()
    await db.refresh(course)
    return course


# ── Listar cursos ─────────────────────────────────────────────────────────────
class TestListCourses:

    async def test_admin_lista_todos_los_cursos(
        self, client: AsyncClient, admin_user: User, db_session: AsyncSession
    ):
        """Admin ve todos los cursos independientemente del docente."""
        await _crear_curso(db_session, "C001", "Cálculo I")
        await _crear_curso(db_session, "C002", "Álgebra Lineal")

        resp = await client.get("/api/v1/courses", headers=auth_header(admin_user))
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        codigos = {c["code"] for c in data}
        assert {"C001", "C002"} == codigos

    async def test_docente_solo_ve_sus_cursos(
        self, client: AsyncClient, teacher_user: User, admin_user: User, db_session: AsyncSession
    ):
        """Docente solo ve los cursos donde es titular."""
        await _crear_curso(db_session, "C003", "Su curso", teacher_id=teacher_user.id)
        await _crear_curso(db_session, "C004", "Ajeno", teacher_id=admin_user.id)

        resp = await client.get("/api/v1/courses", headers=auth_header(teacher_user))
        assert resp.status_code == 200
        data = resp.json()
        # Solo el curso asignado al docente
        assert all(c["teacher_id"] == teacher_user.id for c in data)
        assert any(c["code"] == "C003" for c in data)
        assert not any(c["code"] == "C004" for c in data)

    async def test_lista_sin_cursos_devuelve_lista_vacia(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.get("/api/v1/courses", headers=auth_header(admin_user))
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_sin_token_devuelve_403(self, client: AsyncClient):
        resp = await client.get("/api/v1/courses")
        assert resp.status_code == 403

    async def test_respuesta_incluye_nombre_del_docente(
        self, client: AsyncClient, admin_user: User, teacher_user: User, db_session: AsyncSession
    ):
        """teacher_name debe resolverse aunque no esté en el mismo objeto Course."""
        await _crear_curso(db_session, "C005", "Con docente", teacher_id=teacher_user.id)

        resp = await client.get("/api/v1/courses", headers=auth_header(admin_user))
        assert resp.status_code == 200
        curso = next(c for c in resp.json() if c["code"] == "C005")
        assert curso["teacher_name"] == "Docente Test"


# ── Crear cursos ──────────────────────────────────────────────────────────────
class TestCreateCourse:

    async def test_admin_crea_curso(self, client: AsyncClient, admin_user: User):
        resp = await client.post(
            "/api/v1/courses",
            headers=auth_header(admin_user),
            json={"code": "MAT101", "name": "Matemáticas", "credits": 4, "semester": "2026-I"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["code"] == "MAT101"
        assert data["name"] == "Matemáticas"
        assert data["credits"] == 4
        assert data["semester"] == "2026-I"
        assert data["is_active"] is True

    async def test_docente_puede_crear_curso(
        self, client: AsyncClient, teacher_user: User
    ):
        resp = await client.post(
            "/api/v1/courses",
            headers=auth_header(teacher_user),
            json={"code": "FIS101", "name": "Física I", "credits": 3, "semester": "2026-I"},
        )
        assert resp.status_code == 201

    async def test_estudiante_no_puede_crear_curso(
        self, client: AsyncClient, student_user
    ):
        """PT-RBAC-04: estudiante intenta crear un curso → 403."""
        user, _ = student_user
        resp = await client.post(
            "/api/v1/courses",
            headers=auth_header(user),
            json={"code": "QUI101", "name": "Química", "credits": 3, "semester": "2026-I"},
        )
        assert resp.status_code == 403

    async def test_codigo_duplicado_devuelve_400(
        self, client: AsyncClient, admin_user: User, db_session: AsyncSession
    ):
        """Crear dos cursos con el mismo código → segundo devuelve 400."""
        await _crear_curso(db_session, "DUP001", "Primero")

        resp = await client.post(
            "/api/v1/courses",
            headers=auth_header(admin_user),
            json={"code": "DUP001", "name": "Duplicado", "credits": 2, "semester": "2026-I"},
        )
        assert resp.status_code == 400
        assert "código" in resp.json()["detail"].lower() or "existe" in resp.json()["detail"].lower()

    async def test_crear_curso_con_docente_asignado(
        self, client: AsyncClient, admin_user: User, teacher_user: User
    ):
        resp = await client.post(
            "/api/v1/courses",
            headers=auth_header(admin_user),
            json={
                "code": "INF201",
                "name": "Base de Datos",
                "credits": 4,
                "semester": "2026-I",
                "teacher_id": teacher_user.id,
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["teacher_id"] == teacher_user.id
        assert data["teacher_name"] == "Docente Test"

    async def test_respuesta_no_requiere_teacher_id(
        self, client: AsyncClient, admin_user: User
    ):
        """Curso sin docente asignado es válido."""
        resp = await client.post(
            "/api/v1/courses",
            headers=auth_header(admin_user),
            json={"code": "SIN_DOC", "name": "Sin docente", "credits": 2, "semester": "2026-I"},
        )
        assert resp.status_code == 201
        assert resp.json()["teacher_id"] is None
        assert resp.json()["teacher_name"] is None


# ── Matrículas ────────────────────────────────────────────────────────────────
class TestEnrollment:

    async def test_admin_matricula_estudiante(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        _, student = student_user
        course = await _crear_curso(db_session, "E001", "Curso E")

        resp = await client.post(
            f"/api/v1/courses/{course.id}/enroll",
            headers=auth_header(admin_user),
            json={"student_id": student.id},
        )
        assert resp.status_code == 201
        assert "matricula" in resp.json()["detail"].lower() or "registrada" in resp.json()["detail"].lower()

    async def test_matricula_duplicada_devuelve_400(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-RN-03: segunda matrícula en el mismo curso → 400."""
        _, student = student_user
        course = await _crear_curso(db_session, "E002", "Curso E2")

        # Primera matrícula
        await client.post(
            f"/api/v1/courses/{course.id}/enroll",
            headers=auth_header(admin_user),
            json={"student_id": student.id},
        )
        # Segunda matrícula — debe fallar
        resp = await client.post(
            f"/api/v1/courses/{course.id}/enroll",
            headers=auth_header(admin_user),
            json={"student_id": student.id},
        )
        assert resp.status_code == 400
        assert "matriculado" in resp.json()["detail"].lower()

    async def test_matricula_curso_inexistente_devuelve_404(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        _, student = student_user
        resp = await client.post(
            "/api/v1/courses/99999/enroll",
            headers=auth_header(admin_user),
            json={"student_id": student.id},
        )
        assert resp.status_code == 404

    async def test_matricula_estudiante_inexistente_devuelve_404(
        self, client: AsyncClient, admin_user: User, db_session: AsyncSession
    ):
        course = await _crear_curso(db_session, "E003", "Curso E3")
        resp = await client.post(
            f"/api/v1/courses/{course.id}/enroll",
            headers=auth_header(admin_user),
            json={"student_id": 99999},
        )
        assert resp.status_code == 404

    async def test_docente_no_puede_matricular(
        self, client: AsyncClient, teacher_user: User,
        student_user, db_session: AsyncSession
    ):
        """Solo admin puede matricular (RBAC)."""
        _, student = student_user
        course = await _crear_curso(db_session, "E004", "Curso E4")

        resp = await client.post(
            f"/api/v1/courses/{course.id}/enroll",
            headers=auth_header(teacher_user),
            json={"student_id": student.id},
        )
        assert resp.status_code == 403
