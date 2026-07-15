"""
Pruebas unitarias — Gestión de Usuarios
Cubre: listar, crear, toggle activo/inactivo, permisos RBAC.
"""
import pytest
from httpx import AsyncClient

from app.models import User
from tests.conftest import auth_header


pytestmark = pytest.mark.asyncio


class TestListUsers:

    async def test_admin_puede_listar_usuarios(self, client: AsyncClient, admin_user: User):
        resp = await client.get("/api/v1/users", headers=auth_header(admin_user))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
        assert len(resp.json()) >= 1

    async def test_docente_no_puede_listar_usuarios(self, client: AsyncClient, teacher_user: User):
        resp = await client.get("/api/v1/users", headers=auth_header(teacher_user))
        assert resp.status_code == 403

    async def test_estudiante_no_puede_listar_usuarios(self, client: AsyncClient, student_user):
        user, _ = student_user
        resp = await client.get("/api/v1/users", headers=auth_header(user))
        assert resp.status_code == 403

    async def test_sin_token_no_puede_listar(self, client: AsyncClient):
        resp = await client.get("/api/v1/users")
        assert resp.status_code == 403


class TestCreateUser:

    async def test_admin_crea_usuario_docente(self, client: AsyncClient, admin_user: User):
        resp = await client.post("/api/v1/users", headers=auth_header(admin_user), json={
            "email": "nuevo_docente@test.pe",
            "password": "Pass123!",
            "full_name": "Nuevo Docente",
            "role": "teacher",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "nuevo_docente@test.pe"
        assert data["role"] == "teacher"
        assert data["is_active"] is True
        assert "hashed_password" not in data

    async def test_admin_crea_usuario_estudiante_con_perfil(
        self, client: AsyncClient, admin_user: User, db_session
    ):
        """Al crear usuario student debe crear automáticamente el perfil en students."""
        from sqlalchemy import select
        from app.models import Student

        resp = await client.post("/api/v1/users", headers=auth_header(admin_user), json={
            "email": "nuevo_est@test.pe",
            "password": "Pass123!",
            "full_name": "Nuevo Estudiante",
            "role": "student",
        })
        assert resp.status_code == 201

        result = await db_session.execute(
            select(Student).where(Student.code.like("EST%"))
        )
        students = result.scalars().all()
        assert any(s.school_name == "Por definir" for s in students)

    async def test_crear_usuario_correo_duplicado(self, client: AsyncClient, admin_user: User):
        resp = await client.post("/api/v1/users", headers=auth_header(admin_user), json={
            "email": "admin@test.pe",
            "password": "Pass123!",
            "full_name": "Duplicado",
            "role": "admin",
        })
        assert resp.status_code == 400
        assert "registrado" in resp.json()["detail"].lower()

    async def test_docente_no_puede_crear_usuarios(self, client: AsyncClient, teacher_user: User):
        resp = await client.post("/api/v1/users", headers=auth_header(teacher_user), json={
            "email": "otro@test.pe",
            "password": "Pass123!",
            "full_name": "Otro",
            "role": "teacher",
        })
        assert resp.status_code == 403

    async def test_crear_usuario_admin(self, client: AsyncClient, admin_user: User):
        resp = await client.post("/api/v1/users", headers=auth_header(admin_user), json={
            "email": "otro_admin@test.pe",
            "password": "Admin123!",
            "full_name": "Otro Admin",
            "role": "admin",
        })
        assert resp.status_code == 201
        assert resp.json()["role"] == "admin"


class TestToggleUser:

    async def test_admin_puede_desactivar_usuario(
        self, client: AsyncClient, admin_user: User, teacher_user: User
    ):
        resp = await client.patch(
            f"/api/v1/users/{teacher_user.id}/toggle",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False

    async def test_admin_puede_reactivar_usuario(
        self, client: AsyncClient, admin_user: User, teacher_user: User, db_session
    ):
        teacher_user.is_active = False
        await db_session.commit()

        resp = await client.patch(
            f"/api/v1/users/{teacher_user.id}/toggle",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert resp.json()["is_active"] is True

    async def test_toggle_usuario_inexistente(self, client: AsyncClient, admin_user: User):
        resp = await client.patch(
            "/api/v1/users/99999/toggle",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 404

    async def test_docente_no_puede_togglear(
        self, client: AsyncClient, teacher_user: User, admin_user: User
    ):
        resp = await client.patch(
            f"/api/v1/users/{admin_user.id}/toggle",
            headers=auth_header(teacher_user),
        )
        assert resp.status_code == 403
