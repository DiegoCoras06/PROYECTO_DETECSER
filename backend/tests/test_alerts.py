"""
Pruebas unitarias — Alertas
Cubre: listar (con filtros), gestionar, permisos, campos enriquecidos.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import RiskLevel
from app.models import Alert, User
from tests.conftest import auth_header


pytestmark = pytest.mark.asyncio


async def _crear_alerta(
    db: AsyncSession,
    student_id: int,
    risk_level: RiskLevel = RiskLevel.HIGH,
    is_managed: bool = False,
    score: int | None = 75,
    reason: str | None = "Baja asistencia y cursos desaprobados",
    recommendation: str | None = "Contactar al estudiante",
) -> Alert:
    alert = Alert(
        student_id=student_id,
        risk_level=risk_level,
        message="Riesgo alto detectado.",
        score=score,
        reason=reason,
        recommendation=recommendation,
        is_managed=is_managed,
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)
    return alert


class TestListAlerts:

    async def test_admin_puede_listar_alertas(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        await _crear_alerta(db_session, student.id)

        resp = await client.get("/api/v1/alerts", headers=auth_header(admin_user))
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1

    async def test_respuesta_incluye_campos_enriquecidos(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        """score, reason y recommendation deben estar presentes en la respuesta."""
        _, student = student_user
        await _crear_alerta(db_session, student.id, score=80, reason="Motivo de prueba")

        resp = await client.get("/api/v1/alerts", headers=auth_header(admin_user))
        assert resp.status_code == 200
        alert = resp.json()[0]
        assert alert["score"] == 80
        assert alert["reason"] == "Motivo de prueba"
        assert "recommendation" in alert

    async def test_filtro_por_is_managed_false(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        await _crear_alerta(db_session, student.id, is_managed=False)
        await _crear_alerta(db_session, student.id, is_managed=True)

        resp = await client.get(
            "/api/v1/alerts?is_managed=false", headers=auth_header(admin_user)
        )
        assert resp.status_code == 200
        assert all(not a["is_managed"] for a in resp.json())

    async def test_filtro_por_is_managed_true(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        await _crear_alerta(db_session, student.id, is_managed=True)

        resp = await client.get(
            "/api/v1/alerts?is_managed=true", headers=auth_header(admin_user)
        )
        assert resp.status_code == 200
        assert all(a["is_managed"] for a in resp.json())

    async def test_filtro_por_nivel_riesgo(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        await _crear_alerta(db_session, student.id, risk_level=RiskLevel.HIGH)
        await _crear_alerta(db_session, student.id, risk_level=RiskLevel.MEDIUM)

        resp = await client.get(
            "/api/v1/alerts?risk_level=high", headers=auth_header(admin_user)
        )
        assert resp.status_code == 200
        assert all(a["risk_level"] == "high" for a in resp.json())

    async def test_lista_vacia_sin_alertas(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.get("/api/v1/alerts", headers=auth_header(admin_user))
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_estudiante_no_puede_listar_alertas(
        self, client: AsyncClient, student_user
    ):
        user, _ = student_user
        resp = await client.get("/api/v1/alerts", headers=auth_header(user))
        assert resp.status_code == 403

    async def test_docente_puede_listar_alertas(
        self, client: AsyncClient, teacher_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        await _crear_alerta(db_session, student.id)
        resp = await client.get("/api/v1/alerts", headers=auth_header(teacher_user))
        assert resp.status_code == 200


class TestManageAlert:

    async def test_admin_gestiona_alerta(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        alert = await _crear_alerta(db_session, student.id)

        resp = await client.patch(
            f"/api/v1/alerts/{alert.id}/manage",
            headers=auth_header(admin_user),
            json={"observation": "Se realizó tutoría con el estudiante."},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_managed"] is True
        assert data["observation"] == "Se realizó tutoría con el estudiante."

    async def test_gestionar_alerta_sin_observacion(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        alert = await _crear_alerta(db_session, student.id)

        resp = await client.patch(
            f"/api/v1/alerts/{alert.id}/manage",
            headers=auth_header(admin_user),
            json={},
        )
        assert resp.status_code == 200
        assert resp.json()["is_managed"] is True

    async def test_gestionar_alerta_inexistente(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.patch(
            "/api/v1/alerts/99999/manage",
            headers=auth_header(admin_user),
            json={"observation": "Nada"},
        )
        assert resp.status_code == 404

    async def test_docente_puede_gestionar_alerta(
        self, client: AsyncClient, teacher_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        alert = await _crear_alerta(db_session, student.id)

        resp = await client.patch(
            f"/api/v1/alerts/{alert.id}/manage",
            headers=auth_header(teacher_user),
            json={"observation": "Atendido"},
        )
        assert resp.status_code == 200

    async def test_estudiante_no_puede_gestionar_alerta(
        self, client: AsyncClient, student_user, db_session: AsyncSession
    ):
        user, student = student_user
        alert = await _crear_alerta(db_session, student.id)

        resp = await client.patch(
            f"/api/v1/alerts/{alert.id}/manage",
            headers=auth_header(user),
            json={"observation": "Intento"},
        )
        assert resp.status_code == 403
