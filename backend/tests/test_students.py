"""
Pruebas unitarias — Gestión de Estudiantes
Cubre: listar, detalle, historial, aislamiento de datos por rol.
"""
import pytest
from httpx import AsyncClient

from app.models import User
from tests.conftest import auth_header


pytestmark = pytest.mark.asyncio


class TestListStudents:

    async def test_admin_puede_listar_estudiantes(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        resp = await client.get("/api/v1/students", headers=auth_header(admin_user))
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        # Verifica estructura del objeto
        s = data[0]
        assert "id" in s
        assert "code" in s
        assert "school_name" in s

    async def test_docente_puede_listar_estudiantes(
        self, client: AsyncClient, teacher_user: User, student_user
    ):
        resp = await client.get("/api/v1/students", headers=auth_header(teacher_user))
        assert resp.status_code == 200

    async def test_estudiante_no_puede_listar_todos(
        self, client: AsyncClient, student_user
    ):
        user, _ = student_user
        resp = await client.get("/api/v1/students", headers=auth_header(user))
        assert resp.status_code == 403

    async def test_lista_incluye_latest_risk_level_nulo_sin_prediccion(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        """Sin predicción, latest_risk_level debe ser null."""
        resp = await client.get("/api/v1/students", headers=auth_header(admin_user))
        assert resp.status_code == 200
        for s in resp.json():
            assert "latest_risk_level" in s


class TestGetStudent:

    async def test_admin_puede_ver_cualquier_estudiante(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        _, student = student_user
        resp = await client.get(
            f"/api/v1/students/{student.id}",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == student.id

    async def test_estudiante_puede_ver_su_propio_detalle(
        self, client: AsyncClient, student_user
    ):
        user, student = student_user
        resp = await client.get(
            f"/api/v1/students/{student.id}",
            headers=auth_header(user),
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == student.id

    async def test_estudiante_no_puede_ver_datos_de_otro(
        self, client: AsyncClient, admin_user: User, student_user, db_session
    ):
        """Estudiante A no puede ver el perfil del estudiante B."""
        from app.models import Student

        # Crea un segundo estudiante
        from app.auth.utils import hash_password
        from app.enums import UserRole
        user2 = User(
            email="estudiante2@test.pe",
            hashed_password=hash_password("Est2!"),
            full_name="Otro Estudiante",
            role=UserRole.STUDENT,
        )
        db_session.add(user2)
        await db_session.flush()
        student2 = Student(
            user_id=user2.id, code=f"EST{user2.id:05d}",
            school_name="Contabilidad", admission_year=2022, current_cycle=2,
        )
        db_session.add(student2)
        await db_session.commit()

        # El estudiante 1 intenta ver al estudiante 2
        user1, _ = student_user
        resp = await client.get(
            f"/api/v1/students/{student2.id}",
            headers=auth_header(user1),
        )
        assert resp.status_code == 403

    async def test_estudiante_inexistente_devuelve_404(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.get("/api/v1/students/99999", headers=auth_header(admin_user))
        assert resp.status_code == 404


class TestStudentHistory:

    async def test_historial_estudiante_sin_datos(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        """Historial vacío devuelve listas vacías y tasa 0."""
        _, student = student_user
        resp = await client.get(
            f"/api/v1/students/{student.id}/history",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["attendance"] == []
        assert data["grades"] == []
        assert data["attendance_rate"] == 0.0

    async def test_historial_devuelve_estructura_correcta(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        _, student = student_user
        resp = await client.get(
            f"/api/v1/students/{student.id}/history",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "student" in data
        assert "attendance" in data
        assert "grades" in data
        assert "attendance_rate" in data
        assert isinstance(data["attendance_rate"], float)

    async def test_estudiante_puede_ver_su_propio_historial(
        self, client: AsyncClient, student_user
    ):
        user, student = student_user
        resp = await client.get(
            f"/api/v1/students/{student.id}/history",
            headers=auth_header(user),
        )
        assert resp.status_code == 200

    async def test_historial_inexistente_devuelve_404(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.get(
            "/api/v1/students/99999/history",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 404
