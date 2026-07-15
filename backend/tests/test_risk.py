"""
Pruebas unitarias — Motor de Riesgo y Predicciones
Cubre: cálculo de riesgo manual, historial, permisos, aislamiento.
"""
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import RiskLevel
from app.models import RiskPrediction, User
from tests.conftest import auth_header


pytestmark = pytest.mark.asyncio

# Parche del motor de riesgo completo para tests unitarios puros
# (evita depender de los artefactos ML .pkl en las pruebas)
_MOCK_PREDICTION = {
    "id": 1,
    "student_id": 1,
    "probability": 0.72,
    "risk_level": "high",
    "attendance_rate": 0.60,
    "grade_average": 9.5,
    "failed_courses": 2,
    "feature_importances": {
        "attendance_rate": 0.35, "grade_average": 0.30,
        "failed_courses": 0.20, "absent_streak": 0.10, "task_completion": 0.05,
    },
    "model_version": "rf-v1.0.0",
    "predicted_at": "2026-07-09T12:00:00",
}


class TestCalculateRisk:

    async def test_admin_puede_calcular_riesgo(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        _, student = student_user
        with patch("app.routers.risk.calculate_risk", new_callable=AsyncMock) as mock_calc:
            from app.models import RiskPrediction as RP
            from datetime import datetime
            pred = RiskPrediction(
                id=1, student_id=student.id, probability=0.72,
                risk_level=RiskLevel.HIGH, attendance_rate=0.60,
                grade_average=9.5, failed_courses=2,
                feature_importances={"attendance_rate": 0.35},
                model_version="rf-v1.0.0", predicted_at=datetime(2026, 7, 9, 12, 0),
            )
            mock_calc.return_value = pred

            resp = await client.post(
                f"/api/v1/risk/calculate/{student.id}",
                headers=auth_header(admin_user),
            )
        assert resp.status_code == 201

    async def test_docente_puede_calcular_riesgo(
        self, client: AsyncClient, teacher_user: User, student_user
    ):
        _, student = student_user
        with patch("app.routers.risk.calculate_risk", new_callable=AsyncMock) as mock_calc:
            from datetime import datetime
            pred = RiskPrediction(
                id=2, student_id=student.id, probability=0.45,
                risk_level=RiskLevel.MEDIUM, attendance_rate=0.75,
                grade_average=12.0, failed_courses=0,
                feature_importances={}, model_version="rf-v1.0.0",
                predicted_at=datetime(2026, 7, 9, 12, 0),
            )
            mock_calc.return_value = pred

            resp = await client.post(
                f"/api/v1/risk/calculate/{student.id}",
                headers=auth_header(teacher_user),
            )
        assert resp.status_code == 201

    async def test_estudiante_no_puede_calcular_riesgo(
        self, client: AsyncClient, student_user
    ):
        user, student = student_user
        resp = await client.post(
            f"/api/v1/risk/calculate/{student.id}",
            headers=auth_header(user),
        )
        assert resp.status_code == 403

    async def test_calcular_riesgo_estudiante_inexistente(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.post(
            "/api/v1/risk/calculate/99999",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 404


class TestPredictions:

    async def test_admin_puede_ver_predicciones(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        _, student = student_user
        resp = await client.get(
            f"/api/v1/risk/predictions/{student.id}",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_predicciones_vacias_sin_calculos(
        self, client: AsyncClient, admin_user: User, student_user
    ):
        """Sin predicciones previas devuelve lista vacía."""
        _, student = student_user
        resp = await client.get(
            f"/api/v1/risk/predictions/{student.id}",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_estructura_de_prediccion(
        self, client: AsyncClient, admin_user: User, student_user, db_session: AsyncSession
    ):
        """Verifica la estructura completa del objeto predicción."""
        from datetime import datetime
        _, student = student_user
        pred = RiskPrediction(
            student_id=student.id, probability=0.65,
            risk_level=RiskLevel.MEDIUM, attendance_rate=0.75,
            grade_average=11.5, failed_courses=1,
            feature_importances={"attendance_rate": 0.4},
            model_version="rf-v1.0.0",
            predicted_at=datetime(2026, 7, 9, 12, 0),
        )
        db_session.add(pred)
        await db_session.commit()

        resp = await client.get(
            f"/api/v1/risk/predictions/{student.id}",
            headers=auth_header(admin_user),
        )
        data = resp.json()
        assert len(data) == 1
        p = data[0]
        assert "probability" in p
        assert "risk_level" in p
        assert "attendance_rate" in p
        assert "grade_average" in p
        assert "failed_courses" in p
        assert "feature_importances" in p
        assert "model_version" in p
        assert "predicted_at" in p

    async def test_estudiante_puede_ver_sus_propias_predicciones(
        self, client: AsyncClient, student_user
    ):
        user, student = student_user
        resp = await client.get(
            f"/api/v1/risk/predictions/{student.id}",
            headers=auth_header(user),
        )
        assert resp.status_code == 200

    async def test_estudiante_no_puede_ver_predicciones_de_otro(
        self, client: AsyncClient, student_user, db_session: AsyncSession
    ):
        """Estudiante A no puede ver predicciones del estudiante B."""
        from app.auth.utils import hash_password
        from app.enums import UserRole
        from app.models import Student

        user1, _ = student_user
        user2 = User(
            email="otro2@test.pe",
            hashed_password=hash_password("pass"),
            full_name="Otro", role=UserRole.STUDENT,
        )
        db_session.add(user2)
        await db_session.flush()
        student2 = Student(
            user_id=user2.id, code=f"EST{user2.id:05d}",
            school_name="Test", admission_year=2022, current_cycle=1,
        )
        db_session.add(student2)
        await db_session.commit()

        resp = await client.get(
            f"/api/v1/risk/predictions/{student2.id}",
            headers=auth_header(user1),
        )
        assert resp.status_code == 403

    async def test_predicciones_estudiante_inexistente(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.get(
            "/api/v1/risk/predictions/99999",
            headers=auth_header(admin_user),
        )
        assert resp.status_code == 404
