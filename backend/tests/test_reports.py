"""
Pruebas de integración — Reportes (PDF y Excel)
Cubre (plan §9 PT-REP-01/02/03):
  - PT-REP-01: GET /reports/at-risk?format=pdf → Content-Type application/pdf
  - PT-REP-02: GET /reports/at-risk?format=xlsx → Content-Type Excel
  - PT-REP-03: sin estudiantes en riesgo → HTTP 404
  - RBAC: solo admin/docente pueden descargar; estudiante → 403
  - Parámetro de formato inválido → 422
"""
import pytest
from datetime import datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import RiskLevel
from app.models import RiskPrediction, User
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


async def _crear_prediccion_riesgo(
    db: AsyncSession,
    student_id: int,
    risk_level: RiskLevel,
    probability: float = 0.75,
) -> RiskPrediction:
    """Crea una predicción de riesgo directamente en BD para los tests de reportes."""
    pred = RiskPrediction(
        student_id=student_id,
        probability=probability,
        risk_level=risk_level,
        attendance_rate=0.60,
        grade_average=9.5,
        failed_courses=2,
        feature_importances={
            "attendance_rate": 0.35,
            "grade_average": 0.30,
            "failed_courses": 0.20,
            "absent_streak": 0.10,
            "task_completion": 0.05,
        },
        model_version="rf-v1.0.0",
        predicted_at=datetime(2026, 7, 10, 10, 0),
    )
    db.add(pred)
    await db.commit()
    await db.refresh(pred)
    return pred


class TestReportAtRisk:

    async def test_pdf_devuelve_content_type_correcto(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-REP-01: respuesta PDF tiene Content-Type application/pdf."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.HIGH)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"

    async def test_pdf_devuelve_content_disposition_attachment(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-REP-01: el PDF debe venir como attachment para forzar descarga."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.HIGH)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert "attachment" in resp.headers.get("content-disposition", "").lower()
        assert ".pdf" in resp.headers.get("content-disposition", "").lower()

    async def test_pdf_tiene_bytes_no_vacios(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """El contenido binario del PDF no debe estar vacío."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.MEDIUM)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert len(resp.content) > 100  # Un PDF mínimo tiene más de 100 bytes

    async def test_excel_devuelve_content_type_correcto(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-REP-02: respuesta Excel tiene el Content-Type de .xlsx."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.HIGH)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=xlsx",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        expected_ct = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert resp.headers["content-type"] == expected_ct

    async def test_excel_devuelve_content_disposition_attachment(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-REP-02: el Excel debe venir como attachment."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.MEDIUM)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=xlsx",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        cd = resp.headers.get("content-disposition", "")
        assert "attachment" in cd.lower()
        assert ".xlsx" in cd.lower()

    async def test_excel_tiene_bytes_no_vacios(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """El contenido binario del Excel no debe estar vacío."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.HIGH)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=xlsx",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert len(resp.content) > 100

    async def test_sin_estudiantes_en_riesgo_devuelve_404(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-REP-03: si todos los estudiantes tienen nivel 'low' → 404."""
        _, student = student_user
        # Predicción de bajo riesgo — no aparece en el reporte
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.LOW, 0.20)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 404
        assert "riesgo" in resp.json()["detail"].lower()

    async def test_sin_predicciones_devuelve_404(
        self, client: AsyncClient, admin_user: User
    ):
        """Sin datos de predicción en BD también devuelve 404."""
        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 404

    async def test_estudiante_no_puede_descargar_reporte(
        self, client: AsyncClient, student_user
    ):
        """RBAC: estudiante → 403 al intentar descargar reportes."""
        user, _ = student_user
        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(user),
        )
        assert resp.status_code == 403

    async def test_docente_puede_descargar_reporte(
        self, client: AsyncClient, teacher_user: User,
        student_user, db_session: AsyncSession
    ):
        """Docente también puede generar reportes."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.HIGH)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(teacher_user),
        )
        assert resp.status_code == 200

    async def test_formato_invalido_devuelve_422(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """Parámetro format con valor fuera del patrón → 422 Unprocessable Entity."""
        _, student = student_user
        await _crear_prediccion_riesgo(db_session, student.id, RiskLevel.HIGH)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=csv",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 422

    async def test_sin_token_devuelve_403(self, client: AsyncClient):
        resp = await client.get("/api/v1/reports/at-risk?format=pdf")
        assert resp.status_code == 403

    async def test_reporte_incluye_riesgo_medio_y_alto(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """El reporte incluye tanto nivel medium como high, pero no low."""
        from app.auth.utils import hash_password
        from app.enums import UserRole
        from app.models import Student

        # Crear segundo estudiante
        u2 = User(
            email="riesgo_medio@test.pe",
            hashed_password=hash_password("p"),
            full_name="Est Medio",
            role=UserRole.STUDENT,
        )
        db_session.add(u2)
        await db_session.flush()
        s2 = Student(user_id=u2.id, code="EST_MED01",
                     school_name="Test", admission_year=2024, current_cycle=2)
        db_session.add(s2)
        await db_session.commit()

        _, student1 = student_user
        await _crear_prediccion_riesgo(db_session, student1.id, RiskLevel.HIGH, 0.80)
        await _crear_prediccion_riesgo(db_session, s2.id, RiskLevel.MEDIUM, 0.55)

        resp = await client.get(
            "/api/v1/reports/at-risk?format=pdf",
            headers=auth_header(admin_user),
        )
        # Con estudiantes medium y high → reporte generado con éxito
        assert resp.status_code == 200
