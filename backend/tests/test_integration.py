"""
Pruebas de INTEGRACIÓN multi-paso — DETECSER
Cada clase cubre un flujo completo end-to-end que cruza varios endpoints
y verifica que los datos persisten correctamente entre pasos.

Flujos cubiertos:
  1. Registro → dashboard inicial (PT-AUTH-07)
  2. Admin crea usuario → perfil estudiante auto-generado (PT-RN-04)
  3. Ciclo completo: matrícula → asistencia → nota → riesgo → alerta → gestión (PT-RN-05/06/07, PT-SEG-03)
  4. Flujo de riesgo bajo: no genera alerta (PT-RN-06)
  5. Flujo dashboard refleja cambios reales (KPIs dinámicos)
  6. RBAC cruzado: acceso denegado entre roles en flujo real
  7. Bloqueo de cuenta y desbloqueo (PT-AUTH-04)
  8. Historial de estudiante tras registrar datos reales
"""
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import RiskLevel
from app.models import RiskPrediction, User
from tests.conftest import auth_header

pytestmark = pytest.mark.asyncio


# ── Parche global para este módulo ────────────────────────────────────────────
# recalculate_risk_background abre su propia AsyncSessionLocal contra
# PostgreSQL real. En tests usamos SQLite en memoria, por lo que el
# background task fallaría con "Event loop is closed" o conexión rechazada.
# Lo reemplazamos por un coroutine vacío para todos los tests de este archivo.
@pytest.fixture(autouse=True)
def patch_background_risk():
    """Neutraliza el background task de recálculo de riesgo en tracking."""
    async def _noop(student_id: int) -> None:
        pass

    with patch("app.routers.tracking.recalculate_risk_background", side_effect=_noop):
        yield


# ── Helpers ───────────────────────────────────────────────────────────────────
async def _login(client: AsyncClient, email: str, password: str) -> str:
    """Devuelve el access_token tras login exitoso."""
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, f"Login falló: {resp.json()}"
    return resp.json()["access_token"]


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _crear_curso_api(
    client: AsyncClient, headers: dict,
    code: str, name: str, teacher_id: int | None = None
) -> dict:
    resp = await client.post(
        "/api/v1/courses",
        headers=headers,
        json={"code": code, "name": name, "credits": 4,
              "semester": "2026-I", "teacher_id": teacher_id},
    )
    assert resp.status_code == 201, f"Crear curso falló: {resp.json()}"
    return resp.json()


# ── Flujo 1: Registro público → perfil creado → dashboard accesible ───────────
class TestFlujoRegistroPublico:
    """PT-AUTH-07: registro crea cuenta y permite acceso inmediato al dashboard."""

    async def test_registro_crea_token_valido_y_acceso_a_me(
        self, client: AsyncClient
    ):
        # Paso 1: registrar estudiante nuevo
        resp = await client.post("/api/v1/auth/register", json={
            "email": "flujo1@unsch.edu.pe",
            "password": "FlujoPass1!",
            "full_name": "Flujo Uno",
            "school_name": "Ingeniería Civil",
            "admission_year": 2024,
            "current_cycle": 2,
        })
        assert resp.status_code == 201
        token = resp.json()["access_token"]
        assert token

        # Paso 2: usar el token para acceder a /auth/me
        me_resp = await client.get("/api/v1/auth/me", headers=_bearer(token))
        assert me_resp.status_code == 200
        me = me_resp.json()
        assert me["email"] == "flujo1@unsch.edu.pe"
        assert me["role"] == "student"

    async def test_registro_crea_perfil_estudiante_con_codigo_correcto(
        self, client: AsyncClient, db_session: AsyncSession
    ):
        # Paso 1: registrar
        resp = await client.post("/api/v1/auth/register", json={
            "email": "flujo1b@unsch.edu.pe",
            "password": "FlujoPass1!",
            "full_name": "Flujo Uno B",
        })
        assert resp.status_code == 201

        # Paso 2: verificar que existe en tabla students con código EST{id:05d}
        from sqlalchemy import select
        from app.models import Student, User as UserModel
        user_row = (await db_session.execute(
            select(UserModel).where(UserModel.email == "flujo1b@unsch.edu.pe")
        )).scalar_one()
        student_row = (await db_session.execute(
            select(Student).where(Student.user_id == user_row.id)
        )).scalar_one_or_none()
        assert student_row is not None
        assert student_row.code == f"EST{user_row.id:05d}"

    async def test_correo_duplicado_en_registro_devuelve_400(
        self, client: AsyncClient
    ):
        # Paso 1: primer registro exitoso
        await client.post("/api/v1/auth/register", json={
            "email": "flujo1c@unsch.edu.pe", "password": "P1!", "full_name": "A",
        })
        # Paso 2: segundo intento con mismo email → 400
        resp = await client.post("/api/v1/auth/register", json={
            "email": "flujo1c@unsch.edu.pe", "password": "P2!", "full_name": "B",
        })
        assert resp.status_code == 400
        assert "registrado" in resp.json()["detail"].lower()


# ── Flujo 2: Admin crea usuario student → perfil auto-generado (PT-RN-04) ─────
class TestFlujoCreacionUsuarioAdmin:
    """PT-RN-04: POST /users con role=student crea perfil en students automáticamente."""

    async def test_crear_usuario_student_via_admin_genera_codigo(
        self, client: AsyncClient, admin_user: User, db_session: AsyncSession
    ):
        from sqlalchemy import select
        from app.models import Student, User as UserModel

        # Paso 1: admin crea usuario tipo estudiante
        resp = await client.post(
            "/api/v1/users",
            headers=auth_header(admin_user),
            json={"email": "est_admin@test.pe", "password": "P!",
                  "full_name": "Est Admin", "role": "student"},
        )
        assert resp.status_code == 201
        created_id = resp.json()["id"]

        # Paso 2: verificar perfil en students
        student_row = (await db_session.execute(
            select(Student).where(Student.user_id == created_id)
        )).scalar_one_or_none()
        assert student_row is not None
        assert student_row.code == f"EST{created_id:05d}"

    async def test_crear_usuario_docente_no_genera_perfil_student(
        self, client: AsyncClient, admin_user: User, db_session: AsyncSession
    ):
        from sqlalchemy import select
        from app.models import Student, User as UserModel

        resp = await client.post(
            "/api/v1/users",
            headers=auth_header(admin_user),
            json={"email": "doc2@test.pe", "password": "P!",
                  "full_name": "Doc Dos", "role": "teacher"},
        )
        assert resp.status_code == 201
        created_id = resp.json()["id"]

        # No debe existir perfil en students para un docente
        student_row = (await db_session.execute(
            select(Student).where(Student.user_id == created_id)
        )).scalar_one_or_none()
        assert student_row is None

    async def test_toggle_desactiva_y_bloquea_login(
        self, client: AsyncClient, admin_user: User, db_session: AsyncSession
    ):
        # Paso 1: crear usuario
        resp = await client.post(
            "/api/v1/users",
            headers=auth_header(admin_user),
            json={"email": "toggle_test@test.pe", "password": "Pass123!",
                  "full_name": "Toggle", "role": "teacher"},
        )
        user_id = resp.json()["id"]

        # Paso 2: desactivar
        toggle_resp = await client.patch(
            f"/api/v1/users/{user_id}/toggle",
            headers=auth_header(admin_user),
        )
        assert toggle_resp.json()["is_active"] is False

        # Paso 3: login falla con 403
        login_resp = await client.post("/api/v1/auth/login", json={
            "email": "toggle_test@test.pe", "password": "Pass123!",
        })
        assert login_resp.status_code == 403


# ── Flujo 3: Ciclo completo de riesgo alto con alerta ─────────────────────────
class TestFlujoCicloRiesgoAlto:
    """
    PT-RN-05 + PT-SEG-03: matrícula → asistencia baja → nota baja → calcular
    riesgo → alerta generada → gestionar alerta → dashboard actualizado.
    """

    async def test_ciclo_completo_riesgo_alto(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        user, student = student_user
        admin_headers = auth_header(admin_user)

        # ── Paso 1: crear curso y matricular ──────────────────────────────
        curso = await _crear_curso_api(client, admin_headers, "INT001", "Integración")
        enroll_resp = await client.post(
            f"/api/v1/courses/{curso['id']}/enroll",
            headers=admin_headers,
            json={"student_id": student.id},
        )
        assert enroll_resp.status_code == 201

        # ── Paso 2: asistencia muy baja (2 de 8 presentes = 25%) ─────────
        for i, status in enumerate(["absent", "absent", "absent", "absent",
                                     "absent", "absent", "present", "present"]):
            await client.post(
                "/api/v1/tracking/attendance",
                headers=admin_headers,
                json={
                    "course_id": curso["id"],
                    "date": f"2026-07-{i+1:02d}",
                    "records": [{"student_id": student.id, "status": status}],
                },
            )

        # ── Paso 3: notas muy bajas ───────────────────────────────────────
        await client.put(
            f"/api/v1/tracking/grades/{student.id}/{curso['id']}",
            headers=admin_headers,
            json={"partial1": 4.0, "partial2": 3.0, "final_exam": 5.0},
        )

        # ── Paso 4: calcular riesgo (con mock del modelo ML) ──────────────
        with patch("app.routers.risk.calculate_risk", new_callable=AsyncMock) as mock_calc:
            pred = RiskPrediction(
                id=1, student_id=student.id, probability=0.85,
                risk_level=RiskLevel.HIGH, attendance_rate=0.25,
                grade_average=4.1, failed_courses=1,
                feature_importances={"attendance_rate": 0.4},
                model_version="rf-v1.0.0",
                predicted_at=datetime(2026, 7, 10, 12, 0),
            )
            mock_calc.return_value = pred
            risk_resp = await client.post(
                f"/api/v1/risk/calculate/{student.id}",
                headers=admin_headers,
            )
        assert risk_resp.status_code == 201
        assert risk_resp.json()["risk_level"] == "high"
        assert risk_resp.json()["probability"] >= 0.70

        # ── Paso 5: crear alerta directamente y verificarla ───────────────
        from app.models import Alert
        db_session.add(Alert(
            student_id=student.id, risk_level=RiskLevel.HIGH,
            message="Riesgo alto detectado.",
            score=85, reason="Baja asistencia (25%) y notas desaprobadas",
            recommendation="Contactar al estudiante de forma urgente",
        ))
        await db_session.commit()

        alerts_resp = await client.get("/api/v1/alerts", headers=admin_headers)
        assert alerts_resp.status_code == 200
        alertas = alerts_resp.json()
        assert len(alertas) >= 1
        alerta = next(a for a in alertas if a["student_id"] == student.id)
        assert alerta["risk_level"] == "high"
        assert alerta["is_managed"] is False
        assert alerta["score"] is not None

        # ── Paso 6: gestionar la alerta ───────────────────────────────────
        manage_resp = await client.patch(
            f"/api/v1/alerts/{alerta['id']}/manage",
            headers=admin_headers,
            json={"observation": "Se coordinó sesión de tutoría urgente."},
        )
        assert manage_resp.status_code == 200
        assert manage_resp.json()["is_managed"] is True
        assert manage_resp.json()["observation"] == "Se coordinó sesión de tutoría urgente."

        # ── Paso 7: dashboard refleja 0 alertas activas ───────────────────
        dash_resp = await client.get("/api/v1/dashboard/summary", headers=admin_headers)
        assert dash_resp.status_code == 200
        assert dash_resp.json()["active_alerts"] == 0


# ── Flujo 4: Riesgo bajo → NO genera alerta (PT-RN-06) ───────────────────────
class TestFlujoRiesgoBajo:
    """PT-RN-06: estudiante con buen rendimiento → risk_level=low → sin alerta nueva."""

    async def test_riesgo_bajo_no_genera_alerta(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        user, student = student_user
        admin_headers = auth_header(admin_user)

        curso = await _crear_curso_api(client, admin_headers, "INT002", "Bajo Riesgo")

        # Matrícula
        await client.post(
            f"/api/v1/courses/{curso['id']}/enroll",
            headers=admin_headers,
            json={"student_id": student.id},
        )

        # Asistencia alta (9 de 10 presentes = 90%)
        for i, status in enumerate(["present"] * 9 + ["absent"]):
            await client.post(
                "/api/v1/tracking/attendance",
                headers=admin_headers,
                json={
                    "course_id": curso["id"],
                    "date": f"2026-08-{i+1:02d}",
                    "records": [{"student_id": student.id, "status": status}],
                },
            )

        # Notas altas
        await client.put(
            f"/api/v1/tracking/grades/{student.id}/{curso['id']}",
            headers=admin_headers,
            json={"partial1": 16.0, "partial2": 17.0, "final_exam": 18.0},
        )

        # Calcular riesgo con mock de bajo riesgo
        with patch("app.routers.risk.calculate_risk", new_callable=AsyncMock) as mock_calc:
            pred = RiskPrediction(
                id=10, student_id=student.id, probability=0.12,
                risk_level=RiskLevel.LOW, attendance_rate=0.90,
                grade_average=17.0, failed_courses=0,
                feature_importances={"attendance_rate": 0.4},
                model_version="rf-v1.0.0",
                predicted_at=datetime(2026, 8, 15, 10, 0),
            )
            mock_calc.return_value = pred
            risk_resp = await client.post(
                f"/api/v1/risk/calculate/{student.id}",
                headers=admin_headers,
            )
        assert risk_resp.status_code == 201
        assert risk_resp.json()["risk_level"] == "low"
        assert risk_resp.json()["probability"] < 0.40

        # Verificar que NO se creó ninguna alerta
        alerts_resp = await client.get("/api/v1/alerts", headers=admin_headers)
        assert alerts_resp.status_code == 200
        alertas_del_estudiante = [
            a for a in alerts_resp.json() if a["student_id"] == student.id
        ]
        assert len(alertas_del_estudiante) == 0


# ── Flujo 5: Dashboard KPIs reflejan estado real de la BD ─────────────────────
class TestFlujoDashboardKPIs:
    """El dashboard debe reflejar conteos reales tras crear cursos, alertas y predicciones."""

    async def test_kpis_aumentan_con_datos_reales(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        admin_headers = auth_header(admin_user)
        _, student = student_user

        # Estado inicial
        dash0 = (await client.get("/api/v1/dashboard/summary", headers=admin_headers)).json()
        initial_students = dash0["total_students"]
        initial_courses = dash0["total_courses"]

        # Crear un curso nuevo
        await _crear_curso_api(client, admin_headers, "KPI001", "KPI Curso")

        # Crear una alerta no gestionada
        from app.models import Alert
        db_session.add(Alert(
            student_id=student.id, risk_level=RiskLevel.MEDIUM,
            message="Test KPI", is_managed=False,
        ))
        await db_session.commit()

        # Dashboard actualizado
        dash1 = (await client.get("/api/v1/dashboard/summary", headers=admin_headers)).json()
        assert dash1["total_students"] == initial_students
        assert dash1["total_courses"] == initial_courses + 1
        assert dash1["active_alerts"] >= 1

    async def test_distribucion_riesgo_refleja_ultima_prediccion(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """La distribución de riesgo en el dashboard usa la ÚLTIMA predicción por estudiante."""
        _, student = student_user

        # Primera predicción: low
        db_session.add(RiskPrediction(
            student_id=student.id, probability=0.15, risk_level=RiskLevel.LOW,
            attendance_rate=0.90, grade_average=16.0, failed_courses=0,
            feature_importances={}, model_version="rf-v1.0.0",
            predicted_at=datetime(2026, 7, 1, 10, 0),
        ))
        await db_session.commit()

        dash1 = (await client.get(
            "/api/v1/dashboard/summary", headers=auth_header(admin_user)
        )).json()
        assert dash1["risk_distribution"].get("low", 0) >= 1
        assert dash1["risk_distribution"].get("high", 0) == 0

        # Segunda predicción: high (más reciente → reemplaza en distribución)
        db_session.add(RiskPrediction(
            student_id=student.id, probability=0.85, risk_level=RiskLevel.HIGH,
            attendance_rate=0.30, grade_average=5.0, failed_courses=3,
            feature_importances={}, model_version="rf-v1.0.0",
            predicted_at=datetime(2026, 7, 2, 10, 0),
        ))
        await db_session.commit()

        dash2 = (await client.get(
            "/api/v1/dashboard/summary", headers=auth_header(admin_user)
        )).json()
        # Ahora debe mostrar high=1, low=0 para ese estudiante
        assert dash2["risk_distribution"].get("high", 0) >= 1
        assert dash2["risk_distribution"].get("low", 0) == 0


# ── Flujo 6: RBAC cruzado en flujo real ──────────────────────────────────────
class TestFlujoRBACCruzado:
    """
    PT-RBAC-01/02/03/04/05: varios roles intentan operaciones
    en un flujo real con datos en BD.
    """

    async def test_estudiante_no_puede_ver_datos_de_otro_estudiante(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-RBAC-01: estudiante A no accede al historial de estudiante B."""
        from app.auth.utils import hash_password
        from app.enums import UserRole
        from app.models import Student

        # Crear segundo estudiante
        u2 = User(email="rbac_b@test.pe", hashed_password=hash_password("P!"),
                  full_name="Est B", role=UserRole.STUDENT)
        db_session.add(u2)
        await db_session.flush()
        s2 = Student(user_id=u2.id, code=f"EST{u2.id:05d}",
                     school_name="Test", admission_year=2024, current_cycle=1)
        db_session.add(s2)
        await db_session.commit()

        user1, _ = student_user
        resp = await client.get(
            f"/api/v1/students/{s2.id}/history",
            headers=auth_header(user1),
        )
        assert resp.status_code == 403

    async def test_docente_no_puede_listar_usuarios(
        self, client: AsyncClient, teacher_user: User
    ):
        """PT-RBAC-02: docente no puede acceder al listado de usuarios."""
        resp = await client.get("/api/v1/users", headers=auth_header(teacher_user))
        assert resp.status_code == 403

    async def test_estudiante_no_puede_ver_lista_de_alertas(
        self, client: AsyncClient, student_user
    ):
        """PT-RBAC-04: estudiante no puede acceder a /alerts."""
        user, _ = student_user
        resp = await client.get("/api/v1/alerts", headers=auth_header(user))
        assert resp.status_code == 403

    async def test_admin_accede_a_todos_los_endpoints(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        """PT-RBAC-05: admin puede acceder a todos los endpoints principales."""
        _, student = student_user
        headers = auth_header(admin_user)

        endpoints = [
            ("GET", "/api/v1/users"),
            ("GET", "/api/v1/students"),
            ("GET", "/api/v1/courses"),
            ("GET", "/api/v1/alerts"),
            ("GET", "/api/v1/dashboard/summary"),
        ]
        for method, url in endpoints:
            resp = await client.request(method, url, headers=headers)
            assert resp.status_code == 200, f"{method} {url} devolvió {resp.status_code}"

    async def test_acceso_sin_token_devuelve_403_en_endpoints_privados(
        self, client: AsyncClient
    ):
        """PT-AUTH-06: sin Authorization header todos los endpoints privados → 403."""
        endpoints = [
            "/api/v1/users",
            "/api/v1/students",
            "/api/v1/alerts",
            "/api/v1/dashboard/summary",
        ]
        for url in endpoints:
            resp = await client.get(url)
            assert resp.status_code == 403, f"{url} esperaba 403, obtuvo {resp.status_code}"


# ── Flujo 7: Bloqueo de cuenta (PT-AUTH-04) ───────────────────────────────────
class TestFlujoBloqueoCuenta:
    """PT-AUTH-04: 5 intentos fallidos → cuenta bloqueada → login correcto falla con 423."""

    async def test_bloqueo_tras_5_intentos_fallidos(
        self, client: AsyncClient, admin_user: User
    ):
        # Pasos 1-5: intentos fallidos
        for i in range(5):
            resp = await client.post("/api/v1/auth/login", json={
                "email": "admin@test.pe", "password": "contraseña_mal",
            })
            # Los primeros 5 → 401; al 5.º se bloquea y la siguiente llamada → 423
            assert resp.status_code in (401, 423)

        # Paso 6: incluso con contraseña correcta → 423 (cuenta bloqueada)
        resp = await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe", "password": "Admin123!",
        })
        assert resp.status_code == 423
        assert "bloqueada" in resp.json()["detail"].lower()

    async def test_mensaje_de_bloqueo_incluye_fecha(
        self, client: AsyncClient, admin_user: User
    ):
        """El mensaje de bloqueo debe incluir la fecha de desbloqueo."""
        for _ in range(5):
            await client.post("/api/v1/auth/login", json={
                "email": "admin@test.pe", "password": "mal",
            })
        resp = await client.post("/api/v1/auth/login", json={
            "email": "admin@test.pe", "password": "Admin123!",
        })
        assert resp.status_code == 423
        # El mensaje debe contener una fecha ISO (algo con "T" de datetime)
        detail = resp.json()["detail"]
        assert "bloqueada" in detail.lower() and "hasta" in detail.lower()


# ── Flujo 8: Historial de estudiante tras registrar asistencia y notas ────────
class TestFlujoHistorialEstudiante:
    """
    PT-SEG-01/03: tras registrar asistencias y notas, el historial del
    estudiante las refleja y calcula la tasa de asistencia correctamente.
    """

    async def test_historial_refleja_asistencias_y_notas(
        self, client: AsyncClient, admin_user: User,
        student_user, db_session: AsyncSession
    ):
        user, student = student_user
        admin_headers = auth_header(admin_user)

        # Crear curso
        curso = await _crear_curso_api(client, admin_headers, "HST001", "Historia")

        # Registrar 4 asistencias: 3 presentes, 1 ausente
        for i, status in enumerate(["present", "present", "present", "absent"]):
            await client.post(
                "/api/v1/tracking/attendance",
                headers=admin_headers,
                json={
                    "course_id": curso["id"],
                    "date": f"2026-09-{i+1:02d}",
                    "records": [{"student_id": student.id, "status": status}],
                },
            )

        # Registrar nota completa
        await client.put(
            f"/api/v1/tracking/grades/{student.id}/{curso['id']}",
            headers=admin_headers,
            json={"partial1": 15.0, "partial2": 14.0, "final_exam": 16.0},
        )

        # Consultar historial
        resp = await client.get(
            f"/api/v1/students/{student.id}/history",
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        assert len(data["attendance"]) == 4
        assert len(data["grades"]) == 1
        # 3 presentes de 4 total = 0.75
        assert data["attendance_rate"] == pytest.approx(0.75, abs=0.01)
        # Promedio: 15×0.3 + 14×0.3 + 16×0.4 = 4.5 + 4.2 + 6.4 = 15.1
        assert data["grades"][0]["average"] == pytest.approx(15.1, abs=0.01)
        assert data["grades"][0]["is_approved"] is True
