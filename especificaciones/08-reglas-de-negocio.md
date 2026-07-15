# 08 — Reglas de Negocio

**Sistema:** DETECSER  
**Versión:** 1.0.0  

---

## RN-01 — Cálculo del Promedio de Calificaciones

**Módulo:** Seguimiento / Calificaciones  
**Evento que la activa:** Guardar notas vía `PUT /seguimiento/calificaciones/{id_est}/{id_cur}`

El promedio de un estudiante en un curso se calcula **únicamente cuando las tres notas están registradas**.

```
promedio = parcial1 × 0.30 + parcial2 × 0.30 + examen_final × 0.40
aprobado = (promedio >= 11)
```

- Si falta alguna de las tres notas, `promedio` permanece en `nulo` y `aprobado` también.
- El cálculo es automático — el docente no lo ejecuta manualmente.
- Una vez calculado, se actualiza si se modifica cualquiera de las tres notas.

---

## RN-02 — Recálculo Automático de Riesgo

**Módulo:** Motor de Riesgo  
**Evento que la activa:** Guardar asistencias o calificaciones

Cada vez que se registra o actualiza una asistencia o una calificación, el sistema lanza una **tarea en segundo plano** que recalcula el nivel de riesgo del estudiante afectado.

- La tarea es **no bloqueante**: la respuesta HTTP al docente se devuelve antes de que termine el recálculo.
- Si el recálculo falla silenciosamente (error interno), no afecta la operación principal del docente.
- El recálculo también puede dispararse **manualmente** por un administrador o docente.

---

## RN-03 — Generación Automática de Alertas Enriquecidas

**Módulo:** Motor de Riesgo / Alertas / Datos de prueba
**Evento que la activa:** Fin del canal de predicción o carga del seed

Cuando el motor de riesgo clasifica a un estudiante con nivel `medium` o `high`, crea automáticamente un nuevo registro en la tabla `alertas` con los siguientes campos:

- `message` — mensaje breve predefinido por nivel.
- `score` — puntuación de urgencia 0–100 (calculada por el seed o por el motor en producción).
- `reason` — texto descriptivo del motivo (ej: "Baja asistencia (55%) y cursos desaprobados").
- `recommendation` — acción sugerida al responsable (ej: "Contactar al estudiante para intervención académica urgente").

Las predicciones con nivel `low` **no generan alerta**.
Cada ejecución del motor puede crear una nueva alerta de forma independiente.
Las alertas no se eliminan — solo se marcan como gestionadas.

**Mensajes predefinidos por nivel:**

| Nivel | Mensaje breve |
|---|---|
| `medium` | "Riesgo medio de deserción detectado. Se recomienda seguimiento cercano." |
| `high` | "Riesgo alto de deserción detectado. Se recomienda intervención inmediata." |

**Razones y recomendaciones por perfil del seed:**

| Perfil | Razón (reason) | Recomendación |
|---|---|---|
| `promedio` | "Descenso en rendimiento académico y asistencia del {att}%" | "Realizar seguimiento preventivo y reforzamiento académico" |
| `risky` | "Baja asistencia ({att}%) y cursos desaprobados" | "Contactar al estudiante para intervención académica urgente" |
| `critico` | "Asistencia crítica ({att}%) y bajo rendimiento académico generalizado" | "Derivar a tutoría académica urgente y contactar a la familia" |

---

## RN-04 — Umbrales de Clasificación del Nivel de Riesgo

**Módulo:** Predictor ML  
**Función:** `clasificar_nivel(probabilidad)`

| Probabilidad | Nivel | Acción |
|---|---|---|
| >= 0.70 | `high` (alto) | Crear alerta de intervención inmediata |
| 0.40 – 0.69 | `medium` (medio) | Crear alerta de seguimiento cercano |
| < 0.40 | `low` (bajo) | Sin alerta |

---

## RN-05 — Restricción de Acceso del Docente a sus Cursos

**Módulo:** Seguimiento  
**Validación:** En el servidor, antes de cualquier escritura

Un docente solo puede registrar asistencias y calificaciones en los cursos donde figura como `id_docente`.

- Si intenta operar sobre un curso ajeno → `HTTP 403 Prohibido`.
- El administrador puede operar en cualquier curso sin restricción.
- Esta validación ocurre en el **servidor**, no solo en la interfaz visual.

---

## RN-06 — Aislamiento de Datos del Estudiante

**Módulo:** Estudiantes / Riesgo  
**Validación:** En el servidor

Un usuario con rol `student` solo puede consultar su propia información:
- Su perfil personal.
- Su historial de asistencias y calificaciones.
- Sus predicciones de riesgo.

Si intenta acceder a datos de otro estudiante → `HTTP 403 Prohibido`.

---

## RN-07 — Política de Bloqueo por Intentos Fallidos

**Módulo:** Autenticación  
**Parámetros configurables:** `MAX_INTENTOS_FALLIDOS` y `MINUTOS_BLOQUEO`

| Paso | Comportamiento |
|---|---|
| Intento fallido | `intentos_fallidos += 1` |
| Llega al máximo (5) | `bloqueado_hasta = ahora + 15 min`, `intentos_fallidos = 0` |
| Login exitoso | `intentos_fallidos = 0`, `bloqueado_hasta = null` |
| Petición durante bloqueo | `HTTP 423` con fecha/hora de desbloqueo |

---

## RN-08 — Creación Automática del Perfil de Estudiante

**Módulo:** Usuarios  
**Evento:** `POST /usuarios` con `rol = "student"`

Al crear un usuario con rol estudiante, el sistema genera automáticamente un registro en la tabla `estudiantes`:

- `codigo` = `EST{id_usuario:05d}` (ej: `EST00007` para el usuario con id=7).
- `escuela`, `anio_ingreso` y `ciclo_actual` toman valores por defecto hasta que se actualicen.
- Esta operación es **atómica** — si falla la creación del perfil de estudiante, se revierte también la creación del usuario.

---

## RN-09 — Unicidad de Matrícula

**Módulo:** Cursos / Matrículas  
**Niveles de restricción:** Base de datos + lógica del enrutador

Un estudiante no puede estar matriculado más de una vez en el mismo curso.

- La base de datos tiene restricción `UNIQUE(id_estudiante, id_curso)`.
- El enrutador valida previamente y devuelve `HTTP 400` con mensaje descriptivo antes de intentar la inserción.
- Si el estudiante ya está matriculado, la operación se rechaza completamente (no se actualiza el estado).

---

## RN-10 — Imputación de Variables para el Modelo ML

**Módulo:** Ingeniería de Variables  
**Evento:** Construcción del vector de predicción cuando faltan datos

Si un estudiante no tiene registros suficientes al momento del cálculo, se usan medianas de referencia:

| Variable | Valor por defecto | Justificación |
|---|---|---|
| `tasa_asistencia` | 0.85 | Asistencia promedio esperada |
| `promedio_notas` | 13.0 | Nota promedio del sistema |
| `cursos_desaprobados` | 0 | Sin cursos reprobados asumido |
| `racha_ausencias` | 0 | Sin racha reciente asumida |
| `completitud_tareas` | 0.80 | Completitud razonable asumida |

Esto evita falsos positivos de riesgo alto para estudiantes nuevos sin historial.

---

## RN-11 — Versionado de Predicciones

**Módulo:** Motor de Riesgo / Predictor ML

Cada predicción almacena la versión del modelo que la generó (`version_modelo`). Esto permite:
- Auditar qué modelo produjo cada predicción histórica.
- Comparar predicciones antes y después de actualizar el modelo.
- Mantener trazabilidad completa del historial de riesgo.

---

## RN-12 — Persistencia de Alertas Gestionadas

**Módulo:** Alertas

Las alertas gestionadas **no se eliminan** del sistema. Permanecen con `gestionada = true` y su observación visible. Esto garantiza:
- Trazabilidad de todas las intervenciones realizadas.
- Posibilidad de auditar el historial de gestión de cada estudiante.
- Los reportes históricos siguen siendo precisos.

---

## RN-13 — Registro Público Exclusivo para Estudiantes

**Módulo:** Autenticación — `POST /auth/register`
**Actor:** Usuario sin cuenta previa

El endpoint de registro público asigna **siempre y obligatoriamente** el rol `student`, sin importar lo que envíe el cliente. No existe parámetro para seleccionar otro rol desde este flujo.

- El correo debe ser único en el sistema. Si ya existe → `HTTP 400`.
- Al crearse el usuario, se genera automáticamente el perfil en `estudiantes` con código `EST{id:05d}`.
- La operación es atómica: si falla la creación del perfil de estudiante, se revierte también el usuario.
- La respuesta incluye JWT listo para usar (igual que el login), por lo que el estudiante queda autenticado de inmediato tras registrarse.
- Docentes y administradores deben ser creados por el administrador desde `POST /users`.

---

## RN-14 — Validación de Expiración del JWT en el Cliente

**Módulo:** Frontend — `authStore.ts`
**Evento:** Inicio de la aplicación (carga del módulo Zustand)

Al arrancar la aplicación, antes de cualquier renderizado de rutas, el `authStore` verifica si el token almacenado en `localStorage` sigue siendo válido:

1. Decodifica el payload Base64url del JWT (sin verificar firma — solo para leer `exp`).
2. Compara `payload.exp * 1000` con `Date.now()`.
3. Si el token **expiró** → elimina `localStorage` y el estado queda `token = null` → el usuario ve la pantalla de login.
4. Si el token **sigue vigente** → restaura `{ token, role, fullName }` → el usuario va al dashboard.

Esto evita que un usuario con un token expirado pueda entrar al sistema sin pasar por el login, sin necesidad de hacer una petición al servidor en el arranque.

---

## RN-15 — Cierre de Sesión con Recarga Completa

**Módulo:** Frontend — `Layout.tsx`
**Evento:** Clic en el botón de cerrar sesión

El cierre de sesión sigue este orden estricto:

1. `clearAuth()` — elimina `localStorage` y pone `token = null` en el estado Zustand.
2. `window.location.href = '/login'` — fuerza una recarga completa del navegador.

El uso de `window.location.href` en lugar de `navigate('/login')` de React Router es intencional:
- Garantiza que el estado del router se reinicia completamente.
- Evita condiciones de carrera donde `PublicRoute` podría evaluar el token antes de que el estado Zustand se haya actualizado.
- Al recargar, `loadInitial()` del `authStore` encuentra `localStorage` vacío y arranca con `token = null`.
