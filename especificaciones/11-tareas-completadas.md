# 11 — Estado de tareas completadas

> **Fecha de corte:** Julio 2026  
> **Versión del sistema:** DETECSER v1.0.0  
> **Propósito:** Registro oficial de todas las funcionalidades ya implementadas y verificadas en el código fuente del sistema.

---

## Índice

1. [Stack tecnológico](#1-stack-tecnológico)
2. [Base de datos y modelos](#2-base-de-datos-y-modelos)
3. [Backend — API REST](#3-backend--api-rest)
4. [Motor de riesgo y ML](#4-motor-de-riesgo-y-ml)
5. [Generación de reportes](#5-generación-de-reportes)
6. [Frontend — Interfaz de usuario](#6-frontend--interfaz-de-usuario)
7. [Seguridad y autenticación](#7-seguridad-y-autenticación)
8. [Infraestructura y configuración](#8-infraestructura-y-configuración)
9. [Pruebas](#9-pruebas)
10. [Resumen por módulo](#10-resumen-por-módulo)

---

## 1. Stack tecnológico

### Backend
| Componente | Tecnología | Versión |
|---|---|---|
| Framework web | FastAPI | 0.111.0 |
| Servidor ASGI | Uvicorn | 0.30.1 |
| ORM | SQLAlchemy (async) | 2.0.30 |
| Driver PostgreSQL | asyncpg | 0.29.0 |
| Migraciones | Alembic | 1.13.1 |
| Validación | Pydantic v2 | 2.7.4 |
| Autenticación | python-jose (JWT) | 3.3.0 |
| Hashing contraseñas | passlib + bcrypt | 1.7.4 / 4.1.3 |
| ML | scikit-learn | 1.5.0 |
| Datos sintéticos | pandas + numpy | 2.2.2 / 1.26.4 |
| Serialización modelos | joblib | 1.4.2 |
| PDF | reportlab | 4.2.0 |
| Excel | openpyxl | 3.1.2 |
| Testing | pytest + pytest-asyncio | 8.2.2 / 0.23.7 |

### Frontend
| Componente | Tecnología | Versión |
|---|---|---|
| Framework UI | React | 18.3.1 |
| Lenguaje | TypeScript | 5.5.2 |
| Bundler | Vite | 5.3.1 |
| Estilos | TailwindCSS | 3.4.4 |
| Componentes UI | Radix UI (shadcn) | varios |
| Estado servidor | TanStack Query | 5.45.0 |
| Router | React Router | 6.24.0 |
| Estado global | Zustand | 4.5.2 |
| Formularios | react-hook-form + Zod | 7.52.0 / 3.23.8 |
| Gráficos | Recharts | 2.12.7 |
| HTTP | Axios | 1.7.2 |
| Notificaciones | react-hot-toast | 2.4.1 |
| Iconos | lucide-react | 0.383.0 |
| Testing | Vitest + Testing Library | 1.6.0 |

---

## 2. Base de datos y modelos

### Tablas implementadas

#### `users`
- `id`, `email` (único, indexado), `hashed_password`, `full_name`
- `role` (enum: `admin` / `teacher` / `student`) — indexado
- `is_active`, `failed_logins`, `locked_until`, `created_at`

#### `students`
- `id`, `user_id` (FK → users, único), `code` (único, formato `ESTxxxxx`)
- `school_name`, `admission_year`, `current_cycle`, `dni`, `phone`

#### `courses`
- `id`, `code` (único), `name`, `credits`, `semester`
- `teacher_id` (FK → users, indexado), `is_active`, `created_at`

#### `enrollments`
- `id`, `student_id` (FK), `course_id` (FK)
- Restricción única `(student_id, course_id)`
- `status` (enum: `active` / `withdrawn` / `completed`), `enrolled_at`
- Índices: `ix_enrollment_student_id`, `ix_enrollment_course_id`

#### `attendance`
- `id`, `student_id` (FK), `course_id` (FK), `date`, `status` (enum: `present` / `absent` / `late`)
- `recorded_by` (FK → users), `created_at`
- Restricción única `(student_id, course_id, date)`
- Índices compuestos: `ix_attendance_student_date`, `ix_attendance_course_date`

#### `grades`
- `id`, `student_id` (FK), `course_id` (FK)
- `partial1`, `partial2`, `final_exam`, `average`, `is_approved`
- `recorded_by` (FK → users), `updated_at`
- Restricción única `(student_id, course_id)`
- Índices: `ix_grade_student_id`, `ix_grade_course_id`
- Lógica calculada: `average = partial1×0.3 + partial2×0.3 + final_exam×0.4`

#### `risk_predictions`
- `id`, `student_id` (FK), `probability`, `risk_level` (enum: `low` / `medium` / `high`)
- `attendance_rate`, `grade_average`, `failed_courses`
- `feature_importances` (JSON), `model_version`, `predicted_at`
- Índices compuestos: `ix_riskpred_student_predicted`, `ix_riskpred_risk_level`

#### `alerts`
- `id`, `student_id` (FK), `risk_level`, `message`, `score`, `reason`, `recommendation`
- `is_managed`, `observation`, `managed_by` (FK → users), `managed_at`, `created_at`
- Índices: `ix_alert_student_id`, `ix_alert_is_managed_created`, `ix_alert_risk_level`

### Migraciones
- Migración inicial completa generada con Alembic: `8cf39c794328_initial_schema.py`
- Script de reset de base de datos disponible: `reset_db.py`
- Script de datos semilla: `seed_data.py`

---

## 3. Backend — API REST

Prefijo base: `/api/v1`  
Documentación interactiva disponible en: `/docs` (Swagger UI automático de FastAPI)

### Módulo Auth — `/api/v1/auth`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `POST` | `/auth/login` | Inicio de sesión con email y contraseña. Retorna JWT con rol y nombre. Implementa bloqueo por intentos fallidos (configurable). | Público |
| `POST` | `/auth/register` | Auto-registro exclusivo para estudiantes. Crea `User` + `Student` en una sola transacción. Genera código `ESTxxxxx` automáticamente. | Público |
| `GET` | `/auth/me` | Retorna datos del usuario autenticado. | Autenticado |

Comportamiento de seguridad implementado:
- Bloqueo de cuenta tras N intentos fallidos (configurable en `.env`)
- Mensaje de error genérico para evitar enumeración de usuarios
- Verificación de cuenta desactivada (`is_active`)

---

### Módulo Users — `/api/v1/users`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `GET` | `/users` | Lista todos los usuarios ordenados por fecha de creación. | Admin |
| `POST` | `/users` | Crea usuario con cualquier rol. Si el rol es `student`, crea el registro `Student` asociado automáticamente. | Admin |
| `PATCH` | `/users/{user_id}/toggle` | Activa o desactiva una cuenta. | Admin |

---

### Módulo Students — `/api/v1/students`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `GET` | `/students` | Lista todos los estudiantes con su último nivel de riesgo calculado. Optimizado: 2 queries planas (sin N+1). | Admin, Teacher |
| `GET` | `/students/{student_id}` | Obtiene datos de un estudiante. El estudiante solo puede ver sus propios datos. | Autenticado |
| `GET` | `/students/{student_id}/history` | Historial académico completo: datos del estudiante, lista de asistencias, lista de notas y tasa de asistencia calculada. | Autenticado |

---

### Módulo Courses — `/api/v1/courses`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `GET` | `/courses` | Lista cursos. El docente solo ve sus propios cursos. Resolución de nombre de docente sin N+1. | Autenticado |
| `POST` | `/courses` | Crea un nuevo curso. Valida unicidad de código. | Admin, Teacher |
| `POST` | `/courses/{course_id}/enroll` | Matricula un estudiante en un curso. Valida existencia y evita duplicados. | Admin |

---

### Módulo Tracking — `/api/v1/tracking`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `POST` | `/tracking/attendance` | Registro bulk de asistencia para un curso y fecha. Actualiza si ya existe. Dispara recálculo de riesgo en background para cada estudiante afectado. | Admin, Teacher |
| `GET` | `/tracking/attendance` | Consulta asistencias de un curso. Admite filtro opcional por fecha. | Admin, Teacher |
| `GET` | `/tracking/grades/{student_id}/{course_id}` | Obtiene (o crea) el registro de notas de un estudiante en un curso. | Admin, Teacher |
| `PUT` | `/tracking/grades/{student_id}/{course_id}` | Actualiza notas (parcial1, parcial2, final). Calcula promedio automáticamente. Dispara recálculo de riesgo en background. | Admin, Teacher |

Nota de autorización: los docentes solo pueden operar sobre sus propios cursos.

---

### Módulo Risk — `/api/v1/risk`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `POST` | `/risk/calculate/{student_id}` | Calcula y persiste una nueva predicción de riesgo para el estudiante. Genera alerta automática si el nivel es `medium` o `high`. | Admin, Teacher |
| `GET` | `/risk/predictions/{student_id}` | Lista el historial de predicciones de riesgo de un estudiante, ordenadas por fecha descendente. El estudiante solo puede ver sus propias predicciones. | Autenticado |

---

### Módulo Alerts — `/api/v1/alerts`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `GET` | `/alerts` | Lista alertas con filtros opcionales por `is_managed` y `risk_level`. Incluye nombre del estudiante. Optimizado: 3 queries planas (sin N+1). | Admin, Teacher |
| `PATCH` | `/alerts/{alert_id}/manage` | Marca una alerta como gestionada. Registra observación, usuario responsable y timestamp. | Admin, Teacher |

---

### Módulo Dashboard — `/api/v1/dashboard`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `GET` | `/dashboard/summary` | Retorna: total de estudiantes, total de cursos, alertas activas, distribución de riesgo por nivel (usando última predicción por estudiante), y las 5 alertas más recientes con nombre del estudiante. | Admin, Teacher |

---

### Módulo Reports — `/api/v1/reports`

| Método | Endpoint | Descripción | Acceso |
|---|---|---|---|
| `GET` | `/reports/at-risk?format=pdf` | Genera y descarga reporte PDF de estudiantes en riesgo medio o alto, ordenados por probabilidad descendente. | Admin, Teacher |
| `GET` | `/reports/at-risk?format=xlsx` | Genera y descarga reporte Excel con los mismos datos. | Admin, Teacher |

Columnas del reporte: código, nombre, nivel de riesgo, probabilidad, promedio de notas, tasa de asistencia.

---

## 4. Motor de riesgo y ML

### Modelo de predicción

- **Algoritmo:** Random Forest Classifier (`scikit-learn`)
- **Configuración:** 200 estimadores, profundidad máxima 8, mínimo 5 muestras por hoja
- **Versión:** `rf-v1.0.0`
- **Artefactos:** `ml/artifacts/model.pkl` + `ml/artifacts/scaler.pkl`
- **Entrenamiento:** Datos sintéticos representativos (2 000 muestras), generados con distribuciones beta y normal calibradas para simular comportamiento académico realista.

### Features del modelo (5 variables)

| Variable | Descripción | Cálculo | Valor por defecto (sin datos) |
|---|---|---|---|
| `attendance_rate` | Tasa de asistencia | `clases presentes / total clases` | 0.85 |
| `grade_average` | Promedio de notas | Promedio de `Grade.average` (escala 0-20) | 13.0 |
| `failed_courses` | Cursos desaprobados | Conteo de `Grade.is_approved == False` | 0.0 |
| `absent_streak` | Racha de ausencias recientes | Inasistencias consecutivas más recientes (orden cronológico inverso) | 0.0 |
| `task_completion` | Completitud de tareas | `notas registradas / matrículas totales` | 0.80 |

### Umbrales de clasificación

| Probabilidad | Nivel de riesgo |
|---|---|
| ≥ 0.70 | `high` (Alto) |
| 0.40 – 0.69 | `medium` (Medio) |
| < 0.40 | `low` (Bajo) |

### Flujo de predicción

1. `build_features(db, student_id)` — construye el vector de 5 features con queries SQL agregadas (sin cargar todos los registros en memoria).
2. `predict(features)` — escala con `StandardScaler`, evalúa con el modelo y retorna `(probability, feature_importances, model_version)`.
3. `classify_level(probability)` — aplica los umbrales y retorna el nivel.
4. Se persiste un registro `RiskPrediction` en base de datos.
5. Si el nivel es `medium` o `high`, se crea automáticamente un registro `Alert`.

### Recálculo automático en background

- Implementado con `BackgroundTasks` de FastAPI.
- Se dispara automáticamente en dos eventos:
  - Registro o actualización de asistencia (`POST /tracking/attendance`)
  - Actualización de notas (`PUT /tracking/grades/{student_id}/{course_id}`)
- La operación es no bloqueante: el cliente recibe respuesta inmediata.
- Función: `recalculate_risk_background(student_id)` — abre su propia sesión de base de datos.

### Entrenamiento del modelo

- Script: `python -m ml.train`
- Genera y sobreescribe `model.pkl` y `scaler.pkl` en `ml/artifacts/`.
- Imprime accuracy en entrenamiento al finalizar.

---

## 5. Generación de reportes

### Reporte PDF (`reportlab`)
- Título y cabecera institucional (UNSCH — DETECSER)
- Fecha y hora de generación
- Tabla con filas alternas (blanco / gris claro)
- Cabecera de tabla con fondo oscuro y texto blanco
- Descarga con nombre: `reporte_estudiantes_riesgo.pdf`

### Reporte Excel (`openpyxl`)
- Hoja con nombre "Estudiantes en riesgo"
- Cabecera con fondo oscuro y texto blanco en negrita
- Ancho de columnas ajustado automáticamente al contenido
- Descarga con nombre: `reporte_estudiantes_riesgo.xlsx`

Ambos reportes filtran solo estudiantes con riesgo `medium` o `high`, ordenados por probabilidad descendente.

---

## 6. Frontend — Interfaz de usuario

### Sistema de rutas

| Ruta | Página | Acceso |
|---|---|---|
| `/login` | LoginPage | Público (redirige a `/dashboard` si hay sesión) |
| `/dashboard` | DashboardPage | Todos los roles autenticados |
| `/students` | StudentsPage | Admin, Teacher |
| `/students/:id` | StudentDetailPage | Todos los roles autenticados |
| `/courses` | CoursesPage | Admin, Teacher |
| `/courses/:id/attendance` | AttendancePage | Admin, Teacher |
| `/courses/:id/grades` | GradesPage | Admin, Teacher |
| `/alerts` | AlertsPage | Admin, Teacher |
| `/reports` | ReportsPage | Admin, Teacher |
| `/users` | UsersPage | Solo Admin |
| `/*` | — | Redirige a `/login` |

### Páginas implementadas

#### LoginPage (`/login`)
- Diseño de pantalla completa con degradado institucional y elementos decorativos.
- Dos pestañas: **Iniciar sesión** y **Registrarse** (Radix UI Tabs).
- Login: validación Zod (email + mínimo 6 caracteres), toggle de visibilidad de contraseña.
- Registro: formulario completo con datos de usuario y datos académicos (escuela, año de ingreso, ciclo, DNI, teléfono). Validación de coincidencia de contraseñas.
- Aviso visual que el auto-registro es solo para estudiantes.
- Manejo de errores con toast (cuenta bloqueada, correo duplicado, etc.).

#### DashboardPage (`/dashboard`)
- 4 tarjetas KPI: total de estudiantes, cursos activos, alertas activas, estudiantes con predicción.
- Gráfico de dona (Recharts `PieChart`) con distribución de riesgo por nivel.
- Resumen numérico por nivel (bajo / medio / alto) debajo del gráfico.
- Panel de 5 alertas recientes con nombre del estudiante, badge de nivel, barra de score y botón "Gestionar".
- Indicador visual (ring ámbar) en KPI cuando hay alertas activas o riesgo alto.
- Estado de carga con spinner animado.

#### StudentsPage (`/students`)
- Tabla de estudiantes con columnas: código, nombre, escuela, ciclo, nivel de riesgo (badge).
- Búsqueda en tiempo real por nombre o código (filtro local).
- Enlace "Ver detalle" por fila.

#### StudentDetailPage (`/students/:id`)
- Cabecera con nombre, código, escuela y ciclo del estudiante.
- Botón "Recalcular riesgo" (dispara `POST /risk/calculate/:id`).
- Dos pestañas:
  - **Historial académico:** tabla de asistencias (fecha, estado) + tabla de notas (P1, P2, Final, Promedio, Aprobado) + tasa de asistencia calculada.
  - **Riesgo:** tarjeta con probabilidad actual + badge de nivel + tabla histórica de predicciones.
- Invalidación automática de caché al recalcular.

#### CoursesPage (`/courses`)
- Tabla de cursos con columnas: código, nombre, créditos, docente.
- Acciones por fila: ir a asistencia, ir a notas, matricular estudiante (solo Admin).
- Modal "Nuevo curso" (código, nombre, créditos, semestre) — solo Admin.
- Modal "Matricular estudiante" con selector de estudiante — solo Admin.

#### AttendancePage (`/courses/:id/attendance`)
- Selector de fecha (por defecto: fecha actual).
- Tabla con todos los estudiantes; para cada uno, tres botones de estado: Presente / Tardanza / Ausente.
- Estado seleccionado resaltado con color correspondiente (verde / ámbar / rojo).
- Envío bulk de todos los registros al guardar.
- Toast de confirmación con nota de que el riesgo se recalculará automáticamente.

#### GradesPage (`/courses/:id/grades`)
- Tabla con todos los estudiantes del sistema.
- Campos de entrada inline para Parcial 1, Parcial 2 y Examen Final (rango 0-20, paso 0.1).
- Guardado automático al perder el foco (`onBlur`) con toast de confirmación por estudiante.
- Columna de promedio calculado (actualizado desde backend).
- Fórmula visible en subtítulo: `P1×30% + P2×30% + Final×40%`.

#### AlertsPage (`/alerts`)
- Resumen de 3 tarjetas clickeables por nivel de riesgo (Alto / Medio / Bajo) con conteo de pendientes.
- Filtros por estado (Todas / Pendientes / Gestionadas) y por nivel de riesgo.
- Tarjetas de alerta con: score visual con barra de progreso, nombre del estudiante, badge de nivel, motivo, recomendación y fecha.
- Modal "Gestionar alerta" con resumen del motivo/recomendación y campo de observación de la intervención.
- Actualización optimista: invalida `alerts` y `dashboard-summary` al gestionar.

#### ReportsPage (`/reports`)
- Descripción de las columnas del reporte.
- Botón "Descargar PDF" y botón "Descargar Excel" con estado de carga individual.
- Descarga directa del archivo generado por el backend.

#### UsersPage (`/users`) — Solo Admin
- Tabla de usuarios con columnas: nombre, correo, rol (etiqueta en español), estado.
- Botón toggle "Activar / Desactivar" por fila.
- Modal "Nuevo usuario" (nombre, correo, contraseña, rol).

### Componentes UI reutilizables

| Componente | Descripción |
|---|---|
| `Badge` | Badge de nivel de riesgo (low/medium/high) con colores semánticos |
| `Button` | Botón con variantes (primary, secondary, brand, outline) y estado `isLoading` |
| `Input` | Campo de texto con label integrado |
| `Select` | Selector con label y opciones tipadas |
| `Modal` | Modal reutilizable con overlay y título |
| `Table<T>` | Tabla genérica con columnas configurables y mensaje de estado vacío |
| `Spinner` | Indicador de carga centrado |
| `Layout` | Shell con sidebar de navegación y cabecera con nombre de usuario |
| `PrivateRoute` | Guarda de ruta que valida token y rol permitido |
| `PublicRoute` | Redirige al dashboard si ya hay sesión activa |

Adicionalmente se usan componentes de **shadcn/ui** (sobre Radix UI): `Card`, `Button`, `Input`, `Label`, `Tabs`, `Separator`, `Tooltip`.

---

## 7. Seguridad y autenticación

### JWT (JSON Web Token)
- Biblioteca: `python-jose` con algoritmo `HS256`.
- Payload: `{ sub: email, role, exp }`.
- Expiración configurable vía variable de entorno (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- El frontend decodifica el payload localmente (sin verificar firma) para detectar expiración antes de enviar requests.

### Hashing de contraseñas
- Biblioteca: `passlib` con esquema `bcrypt`, 12 rounds.
- Las contraseñas nunca se almacenan ni se transmiten en texto plano.

### Protección contra fuerza bruta
- Se incrementa `failed_logins` en cada intento fallido.
- Al superar el límite (`MAX_FAILED_LOGINS`, por defecto 5), la cuenta se bloquea por `LOCKOUT_MINUTES` minutos.
- El bloqueo se libera automáticamente al vencer el tiempo o al hacer login exitoso.

### Autorización basada en roles (RBAC)
- Tres roles: `admin`, `teacher`, `student`.
- Dependencia `require(*roles)` en FastAPI: levanta HTTP 403 si el rol del token no está en la lista.
- Lógica de aislamiento: los docentes solo acceden a sus cursos; los estudiantes solo acceden a sus propios datos.

### Persistencia de sesión en frontend
- Token almacenado en `localStorage` bajo la clave `detecser_auth`.
- Al iniciar la aplicación, se verifica la expiración del token. Si expiró, se limpia automáticamente y el usuario es redirigido a login.
- `clearAuth()` limpia el token del store y del localStorage al cerrar sesión.

### CORS
- Configurado en FastAPI con `CORSMiddleware`.
- Orígenes permitidos configurables vía variable de entorno `CORS_ORIGINS`.

---

## 8. Infraestructura y configuración

### Variables de entorno (backend — `.env`)
Las siguientes variables son gestionadas con `pydantic-settings`:

| Variable | Propósito |
|---|---|
| `DATABASE_URL` | URL de conexión a PostgreSQL |
| `SECRET_KEY` | Clave para firmar los JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duración de los tokens |
| `MAX_FAILED_LOGINS` | Intentos antes de bloqueo |
| `LOCKOUT_MINUTES` | Duración del bloqueo |
| `CORS_ORIGINS` | Orígenes permitidos para CORS |

### Acceso asíncrono a base de datos
- `AsyncSession` de SQLAlchemy con driver `asyncpg`.
- `AsyncSessionLocal` expuesto para uso en background tasks (que no tienen acceso a la sesión del request).
- Dependencia `get_db` para inyección en endpoints.

### Optimizaciones de base de datos implementadas
- Eliminación de N+1 en todas las consultas de listado usando queries `IN` planas.
- Índices compuestos estratégicos en las tablas de mayor consulta (`attendance`, `risk_predictions`, `alerts`).
- Conteos con `SELECT COUNT(*)` en lugar de cargar filas para el dashboard.
- Subqueries para obtener la última predicción por estudiante sin ventanas SQL.

---

## 9. Pruebas

### Backend (`pytest`)
Los siguientes archivos de test están implementados:

| Archivo | Módulo cubierto |
|---|---|
| `tests/test_auth.py` | Login, registro, bloqueo de cuenta |
| `tests/test_users.py` | CRUD de usuarios, toggle de estado |
| `tests/test_students.py` | Listado, detalle, historial |
| `tests/test_courses.py` | Listado, creación, matrícula |
| `tests/test_tracking.py` | Asistencia y notas |
| `tests/test_risk.py` | Cálculo de riesgo, historial |
| `tests/test_alerts.py` | Listado con filtros, gestión |
| `tests/test_dashboard.py` | Resumen del dashboard |
| `tests/test_reports.py` | Descarga PDF y Excel |
| `tests/test_integration.py` | Flujo end-to-end completo |
| `tests/conftest.py` | Fixtures compartidos (DB en memoria con SQLite + aiosqlite) |

### Frontend (`Vitest + Testing Library`)
- Configuración de Vitest con `jsdom` disponible.
- Directorio de tests: `src/__tests__/`.
- Comandos disponibles: `npm run test` (ejecución única) y `npm run test:watch` (modo observador).

---

## 10. Resumen por módulo

| Módulo | Backend | Frontend | Estado |
|---|---|---|---|
| Autenticación (login / registro / JWT) | ✅ | ✅ | Completo |
| Gestión de usuarios | ✅ | ✅ | Completo |
| Gestión de estudiantes | ✅ | ✅ | Completo |
| Historial académico del estudiante | ✅ | ✅ | Completo |
| Gestión de cursos | ✅ | ✅ | Completo |
| Matrícula de estudiantes en cursos | ✅ | ✅ | Completo |
| Registro de asistencia (bulk) | ✅ | ✅ | Completo |
| Registro y actualización de notas | ✅ | ✅ | Completo |
| Motor de riesgo (cálculo + clasificación) | ✅ | ✅ | Completo |
| Recálculo automático de riesgo en background | ✅ | N/A | Completo |
| Historial de predicciones de riesgo | ✅ | ✅ | Completo |
| Generación automática de alertas | ✅ | N/A | Completo |
| Gestión de alertas (filtros + observaciones) | ✅ | ✅ | Completo |
| Dashboard resumen con KPIs | ✅ | ✅ | Completo |
| Gráfico de distribución de riesgo | N/A | ✅ | Completo |
| Reporte PDF de estudiantes en riesgo | ✅ | ✅ | Completo |
| Reporte Excel de estudiantes en riesgo | ✅ | ✅ | Completo |
| Protección de rutas por rol | ✅ | ✅ | Completo |
| Bloqueo por intentos fallidos de login | ✅ | N/A | Completo |
| Persistencia de sesión con expiración | N/A | ✅ | Completo |
| Modelo ML (Random Forest entrenado) | ✅ | N/A | Completo |
| Ingeniería de features (5 variables) | ✅ | N/A | Completo |
| Migraciones de base de datos (Alembic) | ✅ | N/A | Completo |
| Datos semilla | ✅ | N/A | Completo |
| Suite de pruebas backend (pytest) | ✅ | N/A | Completo |
| Configuración de pruebas frontend (Vitest) | N/A | ✅ | Completo |

**Total:** 26/26 módulos completados.

---

*Documento generado a partir de la inspección directa del código fuente en julio 2026.*
