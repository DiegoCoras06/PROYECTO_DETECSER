# 04 — Arquitectura del Sistema

**Sistema:** DETECSER  
**Versión:** 1.0.0  

---

## 1. Patrón Arquitectónico

El sistema sigue una arquitectura **Cliente-Servidor de dos capas** con los siguientes patrones:

- **Backend:** MVC — Modelos ORM + Enrutadores (Controladores) + Esquemas Pydantic (Vistas de datos).
- **Frontend:** SPA con estado reactivo — React Query para estado del servidor, Zustand para estado del cliente.
- **Comunicación:** API REST sobre HTTP/JSON con Token Portador (JWT).
- **Sistema de diseño:** shadcn/ui + Tailwind CSS con estilo visual **Claymorfismo** (sombras coloreadas, fondos pastel, bordes blancos, radios generosos).

---

## 2. Diagrama General de Capas

```
┌────────────────────────────────────────────────────────────┐
│                    CLIENTE (Navegador)                     │
│  React 18 + Vite + TypeScript + TailwindCSS                │
│  shadcn/ui (componentes)  │  Claymorfismo (estilo visual)  │
│  Zustand (estado global)  │  React Query (caché servidor)  │
│  Axios (HTTP)             │  React Router v6 (navegación)  │
│  PublicRoute + PrivateRoute (guardas de ruta)              │
└────────────────────────────┬───────────────────────────────┘
                             │ HTTP/REST (JSON)
                             │ Authorization: Bearer <JWT>
┌────────────────────────────▼───────────────────────────────┐
│                    SERVIDOR (Backend)                      │
│  FastAPI 0.111  │  Python 3.12  │  Uvicorn ASGI            │
│  Pydantic v2 (validación) │  SQLAlchemy 2.0 (ORM async)   │
│  ┌────────────────────────────────────────────────────┐    │
│  │         Módulo de Aprendizaje Automático           │    │
│  │   Bosque Aleatorio (scikit-learn) + Escalador      │    │
│  └────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────┐    │
│  │         Módulo de Reportes                         │    │
│  │   ReportLab (PDF)  │  openpyxl (Excel)             │    │
│  └────────────────────────────────────────────────────┘    │
└────────────────────────────┬───────────────────────────────┘
                             │ asyncpg (driver async)
┌────────────────────────────▼───────────────────────────────┐
│                    BASE DE DATOS                           │
│    PostgreSQL 14+  │  Alembic (migraciones de esquema)     │
└────────────────────────────────────────────────────────────┘
```

---

## 3. Componentes del Backend

### 3.1 Punto de Entrada (`principal.py`)
- Instancia de `FastAPI` con título `DETECSER API` y versión `1.0.0`.
- Registra el middleware CORS con orígenes configurables.
- Registra los 9 enrutadores bajo el prefijo `/api/v1`.
- Endpoint de salud: `GET /` → `{ "servicio": "DETECSER API", "estado": "ok" }`.

### 3.2 Enrutadores (9 módulos)

| Enrutador | Prefijo | Archivo | Cambios recientes |
|---|---|---|---|
| Autenticación | `/api/v1/auth` | `routers/auth.py` | **+** `POST /register` (registro público de estudiantes) |
| Usuarios | `/api/v1/users` | `routers/users.py` | Sin cambios |
| Estudiantes | `/api/v1/students` | `routers/students.py` | Sin cambios |
| Cursos | `/api/v1/courses` | `routers/courses.py` | Sin cambios |
| Seguimiento | `/api/v1/tracking` | `routers/tracking.py` | Sin cambios |
| Riesgo | `/api/v1/risk` | `routers/risk.py` | Sin cambios |
| Alertas | `/api/v1/alerts` | `routers/alerts.py` | Sin cambios |
| Panel | `/api/v1/dashboard` | `routers/dashboard.py` | Sin cambios |
| Reportes | `/api/v1/reports` | `routers/reports.py` | Sin cambios |

### 3.3 Modelos ORM (`modelos.py`)
7 clases SQLAlchemy que mapean las tablas de la base de datos:
`Usuario`, `Estudiante`, `Curso`, `Matricula`, `Asistencia`, `Calificacion`, `PrediccionRiesgo`, `Alerta`.

### 3.4 Esquemas Pydantic (`schemas.py`)
Definen los contratos de entrada/salida de la API:
- Entrada: `LoginRequest`, **`RegisterRequest`** (nuevo), `UserCreate`, `CourseCreate`, `AttendanceBulkCreate`, `GradeUpdate`, `AlertManage`, etc.
- Salida: `TokenResponse`, `UserOut`, `StudentOut`, `RiskPredictionOut`, **`AlertOut`** (ampliada con `score`, `reason`, `recommendation`), `DashboardSummary`, etc.

### 3.5 Sistema de Dependencias (`dependencias.py`)
- `obtener_bd` — genera una sesión de base de datos asíncrona por petición.
- `obtener_usuario_actual` — valida el JWT y devuelve el usuario autenticado.
- `requerir(*roles)` — fábrica RBAC que restringe el acceso por rol.

### 3.6 Motor de Riesgo (`motor_riesgo.py`)
Orquestador del ciclo de predicción:
1. `construir_variables(bd, id_estudiante)` — extrae las 5 variables desde la BD.
2. `predecir(variables)` — llama al módulo ML.
3. `clasificar_nivel(probabilidad)` — clasifica en bajo/medio/alto.
4. Persiste `PrediccionRiesgo` y, si aplica, crea `Alerta`.
5. `recalcular_riesgo_segundo_plano(id_estudiante)` — wrapper para `BackgroundTasks`.

---

## 4. Módulo de Aprendizaje Automático

Ubicación: `backend/ml/`

| Archivo | Responsabilidad |
|---|---|
| `ingenieria_variables.py` | Extrae y calcula las 5 variables desde la BD |
| `predictor.py` | Carga artefactos y ejecuta la inferencia |
| `entrenamiento.py` | Genera datos sintéticos, entrena y guarda artefactos |
| `artefactos/modelo.pkl` | Modelo Bosque Aleatorio serializado |
| `artefactos/escalador.pkl` | Escalador estándar serializado |

**Flujo de inferencia:**
```
variables (dict 5 claves)
    → escalador.transformar(vector)
    → modelo.predecir_probabilidad(vector_escalado)[0][1]
    → (probabilidad, importancias, version_modelo)
```

---

## 5. Módulo de Reportes

Ubicación: `backend/reportes/`

| Archivo | Responsabilidad |
|---|---|
| `generador_pdf.py` | Genera PDF A4 con ReportLab |
| `generador_excel.py` | Genera XLSX con openpyxl |

Ambos reciben una lista de filas con los datos de estudiantes en riesgo y devuelven bytes del archivo.

---

## 6. Estructura de Directorios

```
PROYECTO/
├── especificaciones/          # Documentación de diseño (11 archivos .md)
├── backend/
│   ├── app/
│   │   ├── auth/              # JWT + bcrypt (utils.py)
│   │   ├── routers/           # 9 archivos de endpoints (auth.py ampliado con /register)
│   │   ├── config.py          # Settings (pydantic-settings)
│   │   ├── database.py        # Motor async + sesión
│   │   ├── deps.py            # Dependencias: auth + RBAC
│   │   ├── enums.py           # Enumeraciones del dominio
│   │   ├── main.py            # Punto de entrada FastAPI
│   │   ├── models.py          # Modelos ORM (Alert ampliado: score, reason, recommendation)
│   │   ├── risk_engine.py     # Motor de riesgo
│   │   ├── schemas.py         # Esquemas Pydantic (RegisterRequest + AlertOut ampliado)
│   │   └── seed_data.py       # Datos de prueba con 4 perfiles de riesgo
│   ├── ml/
│   │   ├── artifacts/         # model.pkl + scaler.pkl
│   │   ├── feature_engineering.py
│   │   ├── predictor.py
│   │   └── train.py
│   ├── migrations/            # Alembic
│   ├── reports/
│   │   ├── pdf_generator.py
│   │   └── excel_generator.py
│   ├── reset_db.py            # Script para reiniciar el esquema
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/               # Clientes Axios por dominio (auth.ts con register())
    │   ├── components/
    │   │   ├── ui/            # Componentes shadcn/ui (Button, Card, Input, Tabs, Badge, etc.)
    │   │   ├── Layout.tsx     # Sidebar clay + topbar
    │   │   ├── PrivateRoute.tsx
    │   │   └── PublicRoute.tsx  # Nuevo: redirige al dashboard si ya hay sesión
    │   ├── lib/
    │   │   └── utils.ts       # Función cn() (clsx + tailwind-merge)
    │   ├── pages/             # 10 páginas de la SPA (rediseñadas con claymorfismo)
    │   ├── store/
    │   │   └── authStore.ts   # Zustand con validación de expiración JWT en cliente
    │   └── types/             # Interfaces TypeScript (Alert ampliada)
    ├── index.html
    ├── tailwind.config.ts     # Tokens clay (colores pastel, sombras coloreadas)
    └── package.json
```

---

## 7. Flujo de una Petición Típica

```
1. Cliente envía petición HTTP con Bearer Token
2. Middleware CORS valida el origen
3. FastAPI enruta al manejador correspondiente
4. Dependencia obtener_usuario_actual:
   → decodifica JWT → consulta BD → devuelve Usuario
5. Dependencia requerir(rol) verifica el permiso
6. Manejador:
   → valida cuerpo con esquema Pydantic
   → ejecuta consultas ORM asíncronas (asyncpg)
   → aplica reglas de negocio
   → (si escritura) lanza BackgroundTask de riesgo
7. Serializa respuesta con esquema de salida Pydantic
8. Devuelve respuesta HTTP al cliente
```

---

## 8. Decisiones de Diseño Clave

| Decisión | Justificación |
|---|---|
| FastAPI + async | I/O no bloqueante; maneja múltiples peticiones concurrentes sin hilos |
| SQLAlchemy 2.0 async | ORM moderno con tipado completo y sesiones asíncronas |
| Bosque Aleatorio pre-entrenado | Permite predicciones en milisegundos sin re-entrenamiento en línea |
| BackgroundTasks para riesgo | Desacopla la latencia del recálculo de la experiencia del docente |
| JWT stateless | Escala horizontalmente sin necesidad de sesiones compartidas |
| Validación JWT en cliente | `authStore` decodifica el payload y verifica `exp` al arrancar; evita entrar con tokens expirados sin hacer round-trip al servidor |
| `PublicRoute` | Evita que un usuario autenticado vea la pantalla de login; redirige al dashboard |
| `window.location.href` para logout | Garantiza recarga completa del estado; evita condiciones de carrera entre `clearAuth()` y la evaluación del router |
| shadcn/ui | Componentes de bajo nivel sin estilos impuestos; fácil de personalizar con Tailwind |
| Claymorfismo | Sombras coloreadas gruesas + fondos pastel + radios generosos dan identidad visual distintiva y profesional |
| React Query | Gestiona caché, revalidación y estados de carga sin boilerplate |
| Zustand | Estado global mínimo y liviano (solo sesión del usuario) |
| Registro público (`/auth/register`) | Reduce la fricción de incorporación de estudiantes; el rol queda forzado a `student` en el servidor |
| `seed_data.py` con 4 perfiles | Datos de prueba representativos (bajo/medio/alto/crítico) para demostración del sistema sin datos reales |
