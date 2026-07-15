# 09 — Plan de Pruebas

**Sistema:** DETECSER
**Versión:** 1.1.0

---

## 1. Alcance y Objetivos

Este plan cubre las pruebas necesarias para validar que el sistema DETECSER cumple todos los requisitos funcionales y no funcionales. Los objetivos son:

- Verificar que cada endpoint de la API responde correctamente en escenarios válidos e inválidos.
- Validar las reglas de negocio críticas (promedio, clasificación de riesgo, alertas enriquecidas).
- Confirmar que el control de acceso basado en roles funciona correctamente.
- Asegurar que el módulo de ML produce predicciones coherentes con los datos de entrada.
- Verificar los flujos de autenticación: login, registro público, expiración de token y cierre de sesión.
- Validar el comportamiento del sistema de guardas de rutas (`PrivateRoute` y `PublicRoute`).

---

## 2. Niveles de Prueba

| Nivel | Descripción | Herramientas |
|---|---|---|
| **Pruebas unitarias** | Funciones aisladas: cálculo de promedio, clasificación de riesgo, decodificación JWT, imputación de variables | `pytest`, `vitest` |
| **Pruebas de integración** | Endpoints completos con base de datos de prueba (SQLite async) | `pytest` + `httpx` + `pytest-asyncio` |
| **Pruebas de autenticación** | Login, registro, token, bloqueo de cuenta, expiración, logout, RBAC | `pytest` + `httpx` |
| **Pruebas del modelo ML** | Canal de predicción completo con datos de prueba | `pytest` |
| **Pruebas de interfaz (manuales)** | Navegación, guardas de ruta, claymorfismo, descarga de reportes, formularios | Navegador (Chrome/Firefox) |

---

## 3. Casos de Prueba — Autenticación y Sesión

### PT-AUTH-01: Login exitoso
- **Entrada:** `admin@unsch.edu.pe` / `Admin2026!`
- **Resultado esperado:** `HTTP 200` con `access_token`, `role: "admin"` y `full_name`.

### PT-AUTH-02: Credenciales incorrectas
- **Entrada:** contraseña errónea.
- **Resultado esperado:** `HTTP 401`. El mensaje no revela si el correo existe.

### PT-AUTH-03: Cuenta desactivada
- **Entrada:** credenciales correctas de usuario con `is_active = false`.
- **Resultado esperado:** `HTTP 403`.

### PT-AUTH-04: Bloqueo por intentos fallidos
- **Acción:** 5 intentos con contraseña incorrecta.
- **Resultado esperado al 5.º intento:** `HTTP 423` con fecha de desbloqueo en el mensaje.

### PT-AUTH-05: Acceso con token expirado
- **Entrada:** token JWT con `exp` en el pasado.
- **Resultado esperado API:** `HTTP 401`.
- **Resultado esperado frontend:** `authStore.loadInitial()` detecta expiración → `token = null` → usuario ve `/login`.

### PT-AUTH-06: Acceso sin token
- **Acción:** petición a un endpoint protegido sin encabezado `Authorization`.
- **Resultado esperado:** `HTTP 403`.

### PT-AUTH-07: Registro público de estudiante *(nuevo)*
- **Entrada:** `POST /auth/register` con correo nuevo, contraseña, nombre y datos académicos.
- **Resultado esperado:** `HTTP 201` con `access_token`, `role: "student"` y `full_name`.
- **Verificación:** existe registro en `students` con `code = "EST{id:05d}"`.

### PT-AUTH-08: Registro con correo duplicado *(nuevo)*
- **Entrada:** `POST /auth/register` con correo ya registrado.
- **Resultado esperado:** `HTTP 400` con mensaje "El correo ya está registrado".

### PT-AUTH-09: Registro fuerza rol student *(nuevo)*
- **Verificación:** aunque el cliente envíe cualquier dato, el campo `role` de la respuesta siempre es `"student"`.
- **Resultado esperado:** `role: "student"` — no es posible obtener rol `admin` o `teacher` por este endpoint.

### PT-AUTH-10: Cierre de sesión *(nuevo)*
- **Acción (manual):** hacer clic en el ícono de logout en la barra lateral.
- **Resultado esperado:** `localStorage` queda vacío → navegador recarga → aparece `/login`.
- **Verificación:** intentar navegar a `/dashboard` sin token → redirige a `/login`.

---

## 4. Casos de Prueba — Guardas de Ruta (Frontend, manuales)

### PT-RUTA-01: Ruta privada sin sesión
- **Acción:** visitar `http://localhost:5173/dashboard` sin token en `localStorage`.
- **Resultado esperado:** redirige automáticamente a `/login`.

### PT-RUTA-02: Ruta de login con sesión activa
- **Acción:** visitar `http://localhost:5173/login` con token válido en `localStorage`.
- **Resultado esperado:** `PublicRoute` redirige a `/dashboard` sin mostrar el login.

### PT-RUTA-03: Ruta de admin accedida por docente
- **Acción:** docente autenticado visita `/users`.
- **Resultado esperado:** `PrivateRoute` redirige a `/dashboard`.

### PT-RUTA-04: Ruta de admin/docente accedida por estudiante
- **Acción:** estudiante autenticado visita `/alerts`.
- **Resultado esperado:** `PrivateRoute` redirige a `/dashboard`.

### PT-RUTA-05: Token expirado durante sesión activa
- **Acción:** modificar manualmente `localStorage` para poner `exp` en el pasado y recargar.
- **Resultado esperado:** `authStore.loadInitial()` limpia el token → app arranca en `/login`.

---

## 5. Casos de Prueba — Control de Acceso (RBAC)

### PT-RBAC-01: Estudiante accede a datos de otro estudiante
- **Resultado esperado:** `HTTP 403`.

### PT-RBAC-02: Docente accede a la lista de usuarios
- **Resultado esperado:** `HTTP 403`.

### PT-RBAC-03: Docente registra asistencia en curso ajeno
- **Resultado esperado:** `HTTP 403`.

### PT-RBAC-04: Estudiante intenta crear un curso
- **Resultado esperado:** `HTTP 403`.

### PT-RBAC-05: Administrador accede a cualquier endpoint
- **Resultado esperado:** `HTTP 200` o `201`.

---

## 6. Casos de Prueba — Reglas de Negocio

### PT-RN-01: Cálculo de promedio con tres notas
- **Entrada:** `partial1=14.0`, `partial2=12.0`, `final_exam=15.0`
- **Resultado esperado:** `average = 13.8`, `is_approved = true`.

### PT-RN-02: Promedio nulo con notas incompletas
- **Entrada:** solo `partial1=14.0`.
- **Resultado esperado:** `average = null`, `is_approved = null`.

### PT-RN-03: Matrícula duplicada
- **Acción:** matricular al mismo estudiante en el mismo curso dos veces.
- **Resultado esperado:** `HTTP 400` en el segundo intento.

### PT-RN-04: Creación automática de perfil de estudiante (admin)
- **Acción:** `POST /users` con `role = "student"`.
- **Resultado esperado:** registro en `students` con `code = "EST{id:05d}"`.

### PT-RN-05: Alerta generada con riesgo alto
- **Preparación:** estudiante con `attendance_rate = 0.30` y `grade_average = 5.0`.
- **Acción:** calcular riesgo.
- **Resultado esperado:** `risk_level = "high"` y registro en `alerts`.

### PT-RN-06: Sin alerta con riesgo bajo
- **Preparación:** estudiante con `attendance_rate = 0.95` y `grade_average = 17.0`.
- **Acción:** calcular riesgo.
- **Resultado esperado:** `risk_level = "low"` y **ningún** registro nuevo en `alerts`.

### PT-RN-07: Alertas del seed tienen score, reason y recommendation *(nuevo)*
- **Acción:** ejecutar `seed_data.py` y consultar `GET /alerts`.
- **Resultado esperado:** las alertas de perfil `promedio`, `risky` y `critico` tienen `score ≠ null`, `reason ≠ null`, `recommendation ≠ null`.

---

## 7. Casos de Prueba — API de Seguimiento

### PT-SEG-01: Registro masivo de asistencias
- **Entrada:** lista de 5 estudiantes con estados variados.
- **Resultado esperado:** `HTTP 201` con 5 registros. Tarea de recálculo lanzada en segundo plano.

### PT-SEG-02: Actualizar asistencia existente
- **Acción:** registrar asistencia para un estudiante en una fecha ya registrada.
- **Resultado esperado:** el registro se actualiza (no se duplica).

### PT-SEG-03: Actualizar calificaciones y verificar promedio
- **Entrada:** las tres notas completas.
- **Resultado esperado:** `average` calculado correctamente en la respuesta.

---

## 8. Casos de Prueba — Módulo ML

### PT-ML-01: Predicción con variables de bajo riesgo
- **Entrada:** `attendance_rate=0.92`, `grade_average=16.0`, `failed_courses=0`, `absent_streak=0`, `task_completion=0.90`
- **Resultado esperado:** `probability < 0.40`, `risk_level = "low"`.

### PT-ML-02: Predicción con variables de riesgo crítico
- **Entrada:** `attendance_rate=0.35`, `grade_average=4.5`, `failed_courses=5`, `absent_streak=8`, `task_completion=0.20`
- **Resultado esperado:** `probability >= 0.70`, `risk_level = "high"`.

### PT-ML-03: Imputación por datos faltantes
- **Preparación:** estudiante recién registrado sin asistencias ni notas.
- **Acción:** calcular riesgo.
- **Resultado esperado:** predicción completada sin errores usando medianas de referencia.

### PT-ML-04: Artefactos ausentes
- **Preparación:** renombrar temporalmente `model.pkl`.
- **Resultado esperado:** `FileNotFoundError` con mensaje descriptivo.

---

## 9. Casos de Prueba — Reportes

### PT-REP-01: Descargar PDF con datos
- **Resultado esperado:** `Content-Type: application/pdf`, `Content-Disposition: attachment`.

### PT-REP-02: Descargar Excel con datos
- **Resultado esperado:** `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.

### PT-REP-03: Reporte sin estudiantes en riesgo
- **Preparación:** todos los estudiantes con nivel `"low"`.
- **Resultado esperado:** `HTTP 404`.

---

## 10. Casos de Prueba — Interfaz Visual (manuales)

### PT-UI-01: Claymorfismo en login
- **Verificar:** fondo degradado oscuro con orbs blur, logo en caja glassmorphism, card con sombra clay gruesa.

### PT-UI-02: Tabs en login
- **Verificar:** pestaña "Iniciar sesión" activa con elevación clay; pestaña "Registrarse" muestra aviso ámbar y formulario completo.

### PT-UI-03: Sidebar en dashboard
- **Verificar:** degradado indigo, nav link activo con borde blanco, avatar con inicial del usuario, rol debajo del nombre.

### PT-UI-04: Tarjetas KPI en panel
- **Verificar:** 4 tarjetas con fondos pastel distintos (`clay-purple`, `clay-blue`, `clay-amber`, `clay-red`), sombra clay visible.

### PT-UI-05: Tarjetas de alerta
- **Verificar:** `ScoreGauge` clay coloreado por nivel, barra de progreso de score, sección de razón y recomendación visibles.

### PT-UI-06: Modal de gestión
- **Verificar:** header clay coloreado por nivel, textarea con fondo `clay-purple`, botones "Cancelar" y "Marcar gestionada".

---

## 11. Entorno de Pruebas

| Elemento | Configuración |
|---|---|
| Base de datos (tests) | SQLite en memoria (aiosqlite) — aislada por test |
| Cliente HTTP (tests) | `httpx.AsyncClient` con app FastAPI en modo test |
| Fixtures backend | Admin, docente y estudiante creados con `seed_data` simplificado |
| Artefactos ML | Los mismos de producción (`ml/artifacts/model.pkl`) |
| Credenciales del seed | admin / `Admin2026!` · docente / `Docente2026!` · estudiante / `Est2026!` |

---

## 12. Criterios de Aceptación

El sistema se considera listo para entrega cuando:

- [ ] Todos los casos PT-AUTH (01–10) pasan.
- [ ] Todos los casos PT-RUTA (01–05) pasan (manuales).
- [ ] Todos los casos PT-RBAC (01–05) pasan.
- [ ] Todos los casos PT-RN (01–07) pasan.
- [ ] Todos los casos PT-SEG (01–03) pasan.
- [ ] Todos los casos PT-ML (01–04) pasan.
- [ ] Todos los casos PT-REP (01–03) pasan.
- [ ] Todos los casos PT-UI (01–06) pasan (manuales en Chrome y Firefox).
- [ ] El seed carga correctamente con `python reset_db.py && python -m app.seed_data`.
- [ ] Login con `admin@unsch.edu.pe` / `Admin2026!` accede al dashboard.
- [ ] Registro con correo nuevo crea cuenta de estudiante y redirige al dashboard.
- [ ] Cerrar sesión redirige a `/login` y no se puede volver atrás con el botón del navegador sin autenticarse.
