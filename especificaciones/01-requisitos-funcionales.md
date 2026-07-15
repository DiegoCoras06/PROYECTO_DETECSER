# 01 — Requisitos Funcionales

**Sistema:** DETECSER  
**Versión:** 1.0.0  

---

## Convenciones

- **RF-XX** — Identificador único del requisito funcional.
- **Prioridad:** Alta / Media / Baja.
- **Actor:** quién ejecuta la acción.
- **Módulo backend:** enrutador o componente que lo implementa.
- **Pantalla frontend:** página de la SPA que lo presenta.

---

## RF-01 — Autenticación con Control de Roles

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Todos los usuarios |
| Módulo backend | `enrutadores/autenticacion` |
| Pantalla frontend | PáginaInicioSesion |

**Descripción:** El sistema debe permitir que cualquier usuario inicie sesión con su correo electrónico y contraseña. Tras autenticarse correctamente, el sistema emite un token JWT que incluye el rol del usuario. El frontend almacena este token y lo adjunta en cada petición posterior.

**Criterios de aceptación:**
- El inicio de sesión con credenciales correctas devuelve token, rol y nombre completo.
- El inicio de sesión con credenciales incorrectas devuelve `HTTP 401` con mensaje genérico.
- Una cuenta desactivada devuelve `HTTP 403`.
- Una cuenta bloqueada devuelve `HTTP 423` con la fecha/hora de desbloqueo.
- El token expira a las 8 horas.
- Al expirar el token, el cliente es redirigido automáticamente al inicio de sesión.

---

## RF-02 — Gestión de Cuentas de Usuario

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Administrador |
| Módulo backend | `enrutadores/usuarios` |
| Pantalla frontend | PáginaUsuarios |

**Descripción:** El administrador puede crear nuevas cuentas, consultar todos los usuarios del sistema y activar o desactivar cuentas existentes.

**Criterios de aceptación:**
- Se pueden crear usuarios con roles: `administrador`, `docente`, `estudiante`.
- Al crear un usuario con rol `estudiante`, el sistema genera automáticamente su perfil en la tabla `estudiantes` con código `EST{id:05d}`.
- No se pueden crear dos usuarios con el mismo correo electrónico.
- El administrador puede activar o desactivar cualquier cuenta sin eliminarla.
- Los usuarios desactivados no pueden iniciar sesión.

---

## RF-03 — Consulta y Seguimiento de Estudiantes

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Administrador, Docente, Estudiante (solo el propio) |
| Módulo backend | `enrutadores/estudiantes` |
| Pantalla frontend | PáginaEstudiantes, PáginaDetalleEstudiante |

**Descripción:** Los docentes y administradores pueden listar todos los estudiantes con su nivel de riesgo actual. Cualquier usuario puede consultar el detalle e historial académico de un estudiante (el estudiante solo ve el suyo).

**Criterios de aceptación:**
- La lista muestra: código, nombre, escuela, ciclo y último nivel de riesgo.
- Se puede filtrar por nombre/código y por nivel de riesgo.
- El detalle incluye: datos personales, historial de asistencias, calificaciones por curso e historial de predicciones.
- El estudiante que intente acceder a datos de otro recibe `HTTP 403`.

---

## RF-04 — Gestión de Cursos y Matrículas

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Administrador, Docente |
| Módulo backend | `enrutadores/cursos` |
| Pantalla frontend | PáginaCursos |

**Descripción:** Los administradores y docentes pueden crear cursos. Los administradores pueden matricular estudiantes en cursos. El docente solo ve los cursos donde está asignado como responsable.

**Criterios de aceptación:**
- Un curso requiere: código único, nombre, créditos, semestre y docente (opcional).
- No se pueden crear dos cursos con el mismo código.
- La matrícula de un estudiante ya inscrito en el mismo curso devuelve `HTTP 400`.
- El docente ve únicamente los cursos donde `id_docente` coincide con su id.

---

## RF-05 — Registro Masivo de Asistencias

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Administrador, Docente |
| Módulo backend | `enrutadores/seguimiento` |
| Pantalla frontend | PáginaAsistencias |

**Descripción:** El docente puede registrar en una sola operación la asistencia de todos los estudiantes de un curso para una fecha determinada. Los estados posibles son: `presente`, `ausente`, `tardanza`.

**Criterios de aceptación:**
- Solo el docente asignado al curso puede registrar asistencias en él.
- Se registra un único estado por (estudiante, curso, fecha). Si ya existe, se actualiza.
- Tras guardar, se lanza automáticamente el recálculo de riesgo para cada estudiante afectado.
- El docente recibe la respuesta de confirmación sin esperar el recálculo.

---

## RF-06 — Registro y Cálculo de Calificaciones

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Administrador, Docente |
| Módulo backend | `enrutadores/seguimiento` |
| Pantalla frontend | PáginaCalificaciones |

**Descripción:** El docente registra las tres notas de un estudiante en un curso (parcial 1, parcial 2 y examen final). El sistema calcula el promedio automáticamente cuando las tres están disponibles.

**Criterios de aceptación:**
- Las notas se ingresan en escala 0–20.
- El promedio se calcula como: `p1×0.30 + p2×0.30 + final×0.40`.
- El campo `aprobado` se establece como `verdadero` si el promedio >= 11.
- Si falta alguna nota, el promedio permanece en nulo.
- Tras guardar, se recalcula el riesgo del estudiante en segundo plano.

---

## RF-07 — Predicción Automática de Riesgo de Deserción

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Sistema (automático), Administrador, Docente (manual) |
| Módulo backend | `motor_riesgo`, `ml/` |
| Pantalla frontend | PáginaDetalleEstudiante |

**Descripción:** El sistema predice automáticamente la probabilidad de deserción de un estudiante tras cada registro de asistencia o calificación. También se puede disparar manualmente. El resultado incluye: probabilidad, nivel de riesgo e importancia de cada variable.

**Criterios de aceptación:**
- La predicción usa 5 variables: tasa de asistencia, promedio de notas, cursos desaprobados, racha de ausencias y completitud de tareas.
- Si faltan datos, se aplica imputación por medianas de referencia.
- El nivel de riesgo se clasifica como `bajo` (< 0.40), `medio` (0.40–0.69) o `alto` (>= 0.70).
- Cada predicción queda registrada en el historial del estudiante.
- El docente/administrador puede forzar un recálculo manual en cualquier momento.

---

## RF-08 — Generación y Gestión de Alertas

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Sistema (genera), Administrador, Docente (gestiona) |
| Módulo backend | `enrutadores/alertas` |
| Pantalla frontend | PáginaAlertas |

**Descripción:** Cuando un estudiante obtiene nivel de riesgo `medio` o `alto`, el sistema crea automáticamente una alerta. El docente o administrador puede marcarla como gestionada e ingresar una observación.

**Criterios de aceptación:**
- Las alertas con nivel `bajo` no se crean.
- La lista de alertas es filtrable por estado de gestión y nivel de riesgo.
- Al gestionar una alerta, se registra: la observación, el usuario que la gestionó y la fecha/hora.
- Las alertas gestionadas no desaparecen; permanecen visibles con su estado actualizado.

---

## RF-09 — Exportación de Reportes PDF y Excel

| Campo | Valor |
|---|---|
| Prioridad | Media |
| Actor | Administrador, Docente |
| Módulo backend | `enrutadores/reportes`, `reportes/` |
| Pantalla frontend | PáginaReportes |

**Descripción:** El sistema genera reportes descargables con la lista de estudiantes actualmente en riesgo (nivel `medio` o `alto`), incluyendo sus indicadores académicos principales.

**Criterios de aceptación:**
- El reporte incluye: código, nombre, nivel de riesgo, probabilidad (%), promedio de notas y tasa de asistencia.
- Los estudiantes se ordenan por probabilidad de mayor a menor.
- El formato PDF usa hoja A4 con encabezado institucional UNSCH–DETECSER.
- El formato Excel usa una hoja con encabezados estilizados y columnas auto-ajustadas.
- Si no hay estudiantes en riesgo, se devuelve `HTTP 404` con mensaje informativo.

---

## RF-10 — Panel de Control con Indicadores Clave

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Administrador, Docente, Estudiante |
| Módulo backend | `enrutadores/panel` |
| Pantalla frontend | PáginaPanel |

**Descripción:** El panel de control presenta en tiempo real los indicadores más importantes del sistema: totales, distribución de riesgo y alertas recientes.

**Criterios de aceptación:**
- Muestra 4 tarjetas: total de estudiantes, total de cursos, alertas activas y distribución de riesgo.
- Incluye un gráfico de torta con la distribución bajo/medio/alto.
- Muestra las 5 alertas más recientes con nombre del estudiante, nivel y estado.
- Los datos se revalidan automáticamente al volver a enfocar la ventana del navegador.

---

## RF-11 — Registro Público de Estudiantes

| Campo | Valor |
|---|---|
| Prioridad | Alta |
| Actor | Estudiante (sin cuenta previa) |
| Módulo backend | `enrutadores/autenticacion` → `POST /auth/register` |
| Pantalla frontend | PáginaInicioSesion (pestaña "Registrarse") |

**Descripción:** Cualquier persona puede crear una cuenta de estudiante directamente desde la pantalla de acceso, sin necesidad de que un administrador la cree previamente. Al registrarse exitosamente, el sistema emite un JWT y el estudiante queda autenticado de inmediato.

**Criterios de aceptación:**
- El formulario de registro solicita: nombre completo, correo, contraseña (×2), escuela profesional, año de ingreso, ciclo actual, DNI (opcional) y teléfono (opcional).
- El rol asignado es siempre `student` — no se puede elegir otro rol desde este flujo.
- Si el correo ya está registrado, el sistema devuelve `HTTP 400` con mensaje descriptivo.
- Al registrarse correctamente, el sistema crea el perfil en la tabla `estudiantes` con código `EST{id:05d}`.
- La respuesta incluye token JWT, rol y nombre completo (igual que el login).
- El frontend guarda el token en el almacenamiento local y redirige al panel de control.
- La pestaña de registro muestra un aviso claro: "Solo para estudiantes. Docentes y administradores deben solicitar su cuenta al área correspondiente."

---

## Matriz Resumen

| ID | Requisito | Prioridad | Actor principal |
|---|---|---|---|
| RF-01 | Autenticación con control de roles | Alta | Todos |
| RF-02 | Gestión de cuentas de usuario | Alta | Administrador |
| RF-03 | Consulta y seguimiento de estudiantes | Alta | Admin, Docente |
| RF-04 | Gestión de cursos y matrículas | Alta | Admin, Docente |
| RF-05 | Registro masivo de asistencias | Alta | Admin, Docente |
| RF-06 | Registro y cálculo de calificaciones | Alta | Admin, Docente |
| RF-07 | Predicción automática de riesgo | Alta | Sistema |
| RF-08 | Generación y gestión de alertas | Alta | Sistema + Admin/Docente |
| RF-09 | Exportación de reportes PDF/Excel | Media | Admin, Docente |
| RF-10 | Panel de control con KPIs | Alta | Todos |
| RF-11 | Registro público de estudiantes | Alta | Estudiante |
