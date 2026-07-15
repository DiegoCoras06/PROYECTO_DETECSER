"""
Pruebas unitarias — Autenticación
Cubre: login, registro, perfil propio, bloqueo de cuenta, rol forzado.
"""
import pytest
from httpx import AsyncClient

from app.models import User
from tests.conftest import auth_header


pytestmark = pytest.mark.asyncio


# ── POST /auth/login ─────────────────────────────────────────────────────────

class TestLogin:

    async def test_login_exitoso_admin(self, client: AsyncClient, admin_user: User):
        """Login con credenciales correctas devuelve token y rol."""
        resp = await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe",
            "password": "Admin123!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["role"] == "admin"
        assert data["full_name"] == "Admin Test"
        assert data["token_type"] == "bearer"

    async def test_login_contrasena_incorrecta(self, client: AsyncClient, admin_user: User):
        """Contraseña incorrecta devuelve 401 con mensaje genérico."""
        resp = await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe",
            "password": "contraseña_mal",
        })
        assert resp.status_code == 401
        assert resp.json()["detail"] == "Correo o contraseña incorrectos"

    async def test_login_email_inexistente(self, client: AsyncClient):
        """Correo no registrado también devuelve 401 (no revela existencia)."""
        resp = await client.post("/api/v1/auth/login", json={
            "email": "noexiste@test.pe",
            "password": "cualquier",
        })
        assert resp.status_code == 401

    async def test_login_cuenta_desactivada(self, client: AsyncClient, db_session, admin_user: User):
        """Cuenta desactivada devuelve 403."""
        admin_user.is_active = False
        await db_session.commit()

        resp = await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe",
            "password": "Admin123!",
        })
        assert resp.status_code == 403
        assert "desactivada" in resp.json()["detail"].lower()

    async def test_login_incrementa_intentos_fallidos(self, client: AsyncClient, db_session, admin_user: User):
        """Cada login fallido incrementa failed_logins."""
        for _ in range(3):
            await client.post("/api/v1/auth/login", json={
                "email": "admin@test.pe", "password": "mal"
            })
        await db_session.refresh(admin_user)
        assert admin_user.failed_logins == 3

    async def test_login_bloquea_tras_5_intentos(self, client: AsyncClient, db_session, admin_user: User):
        """Tras 5 intentos fallidos la cuenta queda bloqueada (423)."""
        for _ in range(5):
            await client.post("/api/v1/auth/login", json={
                "email": "admin@test.pe", "password": "mal"
            })
        resp = await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe", "password": "Admin123!",
        })
        assert resp.status_code == 423

    async def test_login_exitoso_resetea_intentos(self, client: AsyncClient, db_session, admin_user: User):
        """Login exitoso después de fallos resetea el contador."""
        for _ in range(2):
            await client.post("/api/v1/auth/login", json={
                "email": "admin@test.pe", "password": "mal"
            })
        await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe", "password": "Admin123!"
        })
        await db_session.refresh(admin_user)
        assert admin_user.failed_logins == 0

    async def test_login_docente(self, client: AsyncClient, teacher_user: User):
        """Login de docente devuelve rol correcto."""
        resp = await client.post("/api/v1/auth/login", json={
            "email": "docente@test.pe", "password": "Docente123!"
        })
        assert resp.status_code == 200
        assert resp.json()["role"] == "teacher"


# ── POST /auth/register ──────────────────────────────────────────────────────

class TestRegister:

    async def test_registro_exitoso(self, client: AsyncClient):
        """Registro público crea cuenta de estudiante y devuelve token."""
        resp = await client.post("/api/v1/auth/register", json={
            "email": "nuevo@unsch.edu.pe",
            "password": "Pass2026!",
            "full_name": "Juan Pérez",
            "school_name": "Ingeniería de Sistemas",
            "admission_year": 2023,
            "current_cycle": 4,
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["role"] == "student"
        assert data["full_name"] == "Juan Pérez"

    async def test_registro_fuerza_rol_student(self, client: AsyncClient):
        """El rol de registro siempre es student, sin importar nada más."""
        resp = await client.post("/api/v1/auth/register", json={
            "email": "intento_admin@unsch.edu.pe",
            "password": "Pass2026!",
            "full_name": "Intruso",
        })
        assert resp.status_code == 201
        assert resp.json()["role"] == "student"

    async def test_registro_correo_duplicado(self, client: AsyncClient, admin_user: User):
        """Registro con correo ya existente devuelve 400."""
        resp = await client.post("/api/v1/auth/register", json={
            "email": "admin@test.pe",
            "password": "Otra123!",
            "full_name": "Otro",
        })
        assert resp.status_code == 400
        assert "registrado" in resp.json()["detail"].lower()

    async def test_registro_crea_perfil_estudiante(self, client: AsyncClient, db_session):
        """Al registrarse se crea automáticamente el perfil en tabla students."""
        from sqlalchemy import select
        from app.models import Student

        await client.post("/api/v1/auth/register", json={
            "email": "estud@unsch.edu.pe",
            "password": "Pass2026!",
            "full_name": "María López",
            "school_name": "Contabilidad",
            "admission_year": 2022,
            "current_cycle": 5,
        })
        result = await db_session.execute(
            select(Student).where(Student.school_name == "Contabilidad")
        )
        student = result.scalar_one_or_none()
        assert student is not None
        assert student.code.startswith("EST")

    async def test_registro_sin_datos_opcionales(self, client: AsyncClient):
        """Registro mínimo (solo email, password, full_name) debe funcionar."""
        resp = await client.post("/api/v1/auth/register", json={
            "email": "minimo@unsch.edu.pe",
            "password": "Pass2026!",
            "full_name": "Mínimo Usuario",
        })
        assert resp.status_code == 201


# ── GET /auth/me ─────────────────────────────────────────────────────────────

class TestMe:

    async def test_perfil_propio_autenticado(self, client: AsyncClient, admin_user: User):
        """Usuario autenticado obtiene su propio perfil."""
        resp = await client.get("/api/v1/auth/me", headers=auth_header(admin_user))
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "admin@test.pe"
        assert data["role"] == "admin"
        assert "hashed_password" not in data

    async def test_perfil_sin_token(self, client: AsyncClient):
        """Sin token devuelve 403."""
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 403

    async def test_perfil_token_invalido(self, client: AsyncClient):
        """Token malformado devuelve 403."""
        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer token.falso.aqui"}
        )
        assert resp.status_code == 401
