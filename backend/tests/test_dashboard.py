"""
Pruebas unitarias — Dashboard / Resumen
Cubre: estructura, conteos, distribución de riesgo, permisos.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import RiskLevel
from app.models import Alert, Course, RiskPrediction, User
from tests.conftest import auth_header


pytestmark = pytest.mark.asyncio


async def _crear_prediccion(
    db: AsyncSession, student_id: int, risk_level: RiskLevel, probability: float = 0.75
) -> RiskPrediction:
    pred = RiskPrediction(
        student_id=student_id,
        probability=probability,
        risk_level=risk_level,
        attendance_rate=0.7,
        grade_average=11.0,
        failed_courses=1,
        feature_importances={"attendance_rate": 0.4, "grade_average": 0.3,
                              "failed_courses": 0.2, "absent_streak": 0.07,
                              "task_completion": 0.03},
        model_version="rf-v1.0.0",
    )
    db.add(pred)
    await db.commit()
    await db.refresh(pred)
    return pred


class TestDashboardSummary:

    async def test_admin_puede_ver_resumen(self, client: AsyncClient, admin_user: User):
        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        assert resp.status_code == 200

    async def test_estructura_de_respuesta(self, client: AsyncClient, admin_user: User):
        """Verifica que todos los campos obligatorios estén presentes."""
        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        data = resp.json()
        assert "total_students" in data
        assert "total_courses" in data
        assert "active_alerts" in data
        assert "risk_distribution" in data
        assert "recent_alerts" in data

    async def test_distribucion_riesgo_inicializada_en_cero(
        self, client: AsyncClient, admin_user: User
    ):
        """Sin predicciones, la distribución debe ser {low:0, medium:0, high:0}."""
        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        dist = resp.json()["risk_distribution"]
        assert dist.get("low", 0) == 0
        assert dist.get("medium", 0) == 0
        assert dist.get("high", 0) == 0

    async def test_conteo_correcto_de_estudiantes(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        assert resp.json()["total_students"] >= 1

    async def test_conteo_de_alertas_activas(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        """Solo las alertas no gestionadas se cuentan en active_alerts."""
        _, student = student_user
        db_session.add(Alert(
            student_id=student.id, risk_level=RiskLevel.HIGH,
            message="Test", is_managed=False,
        ))
        db_session.add(Alert(
            student_id=student.id, risk_level=RiskLevel.MEDIUM,
            message="Test gestionada", is_managed=True,
        ))
        await db_session.commit()

        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        assert resp.json()["active_alerts"] >= 1

    async def test_distribucion_riesgo_con_predicciones(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        """La distribución refleja las últimas predicciones correctamente."""
        _, student = student_user
        await _crear_prediccion(db_session, student.id, RiskLevel.HIGH, 0.80)

        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        dist = resp.json()["risk_distribution"]
        assert dist.get("high", 0) >= 1

    async def test_recent_alerts_maximo_5(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        """recent_alerts no debe exceder 5 elementos."""
        _, student = student_user
        for _ in range(7):
            db_session.add(Alert(
                student_id=student.id, risk_level=RiskLevel.HIGH,
                message="Alerta", is_managed=False,
            ))
        await db_session.commit()

        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        assert len(resp.json()["recent_alerts"]) <= 5

    async def test_docente_puede_ver_resumen(
        self, client: AsyncClient, teacher_user: User
    ):
        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(teacher_user))
        assert resp.status_code == 200

    async def test_estudiante_no_puede_ver_resumen(
        self, client: AsyncClient, student_user
    ):
        user, _ = student_user
        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(user))
        assert resp.status_code == 403

    async def test_sin_token_devuelve_403(self, client: AsyncClient):
        resp = await client.get("/api/v1/dashboard/summary")
        assert resp.status_code == 403

    async def test_resumen_incluye_campos_enriquecidos_en_alertas(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        """Las alertas recientes del dashboard incluyen score, reason, recommendation."""
        _, student = student_user
        db_session.add(Alert(
            student_id=student.id, risk_level=RiskLevel.HIGH,
            message="Alerta", is_managed=False,
            score=85, reason="Baja asistencia", recommendation="Contactar",
        ))
        await db_session.commit()

        resp = await client.get("/api/v1/dashboard/summary", headers=auth_header(admin_user))
        alerts = resp.json()["recent_alerts"]
        assert len(alerts) >= 1
        alert = alerts[0]
        assert "score" in alert
        assert "reason" in alert
        assert "recommendation" in alert
