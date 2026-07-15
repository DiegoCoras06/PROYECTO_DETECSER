# 03 — Casos de Uso

**Sistema:** DETECSER  
**Versión:** 1.0.0  

---

## Actores

| Actor | Descripción |
|---|---|
| **Administrador** | Gestión total del sistema |
| **Docente** | Gestión de sus cursos asignados |
| **Estudiante** | Consulta de sus propios datos |
| **Sistema** | Acciones automáticas (recálculo de riesgo, alertas) |

---

## CU-01 — Iniciar Sesión

**Actor principal:** Todos los usuarios  
**Precondición:** El usuario tiene una cuenta activa y no bloqueada.  
**Postcondición:** El usuario obtiene un token JWT y accede al panel de control.

**Flujo principal:**
1. El usuario ingresa su correo electrónico y contraseña.
2. El sistema verifica que la cuenta exista, esté activa y no bloqueada.
3. El sistema verifica que la contraseña sea correcta.
4. El sistema genera un token JWT con duración de 8 horas.
5. El frontend almacena el token en el almacenamiento local.
6. El usuario es redirigido al panel de control.

**Flujos alternativos:**
- **A1 — Credenciales incorrectas:** El sistema incrementa el contador de intentos fallidos. Si llega a 5, bloquea la cuenta 15 minutos y responde `HTTP 423`. Si no, responde `HTTP 401`.
- **A2 — Cuenta desactivada:** El sistema responde `HTTP 403`.
- **A3 — Cuenta bloqueada:** El sistema responde `HTTP 423` con la fecha de desbloqueo.

---

## CU-02 — Registrar Asistencia

**Actor principal:** Docente, Administrador  
**Precondición:** El docente está autenticado y tiene un curso asignado.  
**Postcondición:** Las asistencias quedan registradas y el riesgo de cada estudiante se recalcula en segundo plano.

**Flujo principal:**
1. El docente abre la página de asistencias de un curso.
2. Selecciona la fecha de la clase.
3. Para cada estudiante matriculado, marca el estado: `presente`, `ausente` o `tardanza`.
4. El docente confirma el registro.
5. El sistema guarda cada registro (o actualiza si ya existía para esa fecha).
6. El sistema lanza una tarea en segundo plano por cada estudiante afectado para recalcular su riesgo.
7. El sistema responde con confirmación al docente.

**Flujos alternativos:**
- **A1 — Curso no pertenece al docente:** El sistema responde `HTTP 403`.
- **A2 — Riesgo elevado detectado (segundo plano):** El sistema crea automáticamente una alerta.

---

## CU-03 — Registrar Calificaciones

**Actor principal:** Docente, Administrador  
**Precondición:** El estudiante está matriculado en el curso.  
**Postcondición:** Las notas quedan guardadas, el promedio se calcula si corresponde, y el riesgo se recalcula.

**Flujo principal:**
1. El docente abre la página de calificaciones de un curso.
2. Para un estudiante, ingresa una o más notas: `parcial1`, `parcial2`, `examen_final`.
3. El sistema actualiza las notas.
4. Si las tres notas están presentes, calcula: `promedio = p1×0.30 + p2×0.30 + final×0.40`.
5. Establece `aprobado = verdadero` si promedio >= 11.
6. Lanza recálculo de riesgo en segundo plano.

**Flujos alternativos:**
- **A1 — Solo algunas notas ingresadas:** El promedio permanece en nulo hasta que las tres estén disponibles.
- **A2 — Curso no pertenece al docente:** `HTTP 403`.

---

## CU-04 — Consultar Historial de Estudiante

**Actor principal:** Administrador, Docente, Estudiante (solo el propio)  
**Precondición:** El usuario está autenticado.  
**Postcondición:** Se muestra el historial completo del estudiante.

**Flujo principal:**
1. El usuario navega a la página de detalle de un estudiante.
2. El sistema verifica que el usuario tenga permiso de acceso.
3. El sistema recupera: datos personales, historial de asistencias, calificaciones por curso y predicciones de riesgo.
4. El frontend presenta la información en pestañas.

**Flujos alternativos:**
- **A1 — Estudiante accede a datos de otro:** `HTTP 403`.
- **A2 — Estudiante no existe:** `HTTP 404`.

---

## CU-05 — Gestionar Alerta

**Actor principal:** Administrador, Docente  
**Precondición:** Existe al menos una alerta sin gestionar.  
**Postcondición:** La alerta queda marcada como gestionada con su observación.

**Flujo principal:**
1. El usuario navega a la página de alertas.
2. Filtra por alertas no gestionadas (opcional: por nivel de riesgo).
3. Selecciona una alerta y hace clic en "Gestionar".
4. Ingresa una observación en el modal.
5. El sistema marca `gestionada = verdadero`, guarda la observación, el usuario y la fecha/hora.
6. La lista de alertas se refresca automáticamente.

---

## CU-06 — Descargar Reporte de Estudiantes en Riesgo

**Actor principal:** Administrador, Docente  
**Precondición:** Existen estudiantes con nivel de riesgo `medio` o `alto`.  
**Postcondición:** El navegador descarga el archivo generado.

**Flujo principal:**
1. El usuario navega a la página de reportes.
2. Selecciona el formato: PDF o Excel.
3. El sistema consulta la última predicción de cada estudiante.
4. Filtra y ordena por probabilidad descendente.
5. Genera el archivo y lo envía con encabezado de descarga.
6. El navegador descarga el archivo automáticamente.

**Flujos alternativos:**
- **A1 — No hay estudiantes en riesgo:** El sistema responde `HTTP 404`.

---

## CU-07 — Crear Usuario

**Actor principal:** Administrador  
**Precondición:** El correo no está registrado previamente.  
**Postcondición:** La cuenta queda creada y, si el rol es `estudiante`, también su perfil.

**Flujo principal:**
1. El administrador abre la página de usuarios y hace clic en "Nuevo usuario".
2. Ingresa: correo, contraseña, nombre completo y rol.
3. El sistema valida que el correo no exista.
4. Crea el registro en `usuarios` con la contraseña cifrada.
5. Si el rol es `estudiante`, crea automáticamente el registro en `estudiantes` con código `EST{id:05d}`.
6. La tabla de usuarios se refresca con el nuevo registro.

**Flujos alternativos:**
- **A1 — Correo duplicado:** El sistema responde `HTTP 400`.

---

## CU-08 — Calcular Riesgo Manualmente

**Actor principal:** Administrador, Docente  
**Precondición:** El estudiante existe en el sistema.  
**Postcondición:** Se genera y guarda una nueva predicción de riesgo.

**Flujo principal:**
1. El usuario accede al detalle de un estudiante.
2. Hace clic en "Calcular riesgo ahora".
3. El sistema extrae las 5 variables académicas del estudiante.
4. Aplica imputación si faltan datos.
5. El modelo predice la probabilidad de deserción.
6. Se guarda la predicción y, si el nivel es `medio` o `alto`, se crea una alerta.
7. La pestaña de predicciones se actualiza con el nuevo resultado.

---

## CU-09 — Matricular Estudiante en Curso

**Actor principal:** Administrador  
**Precondición:** El estudiante y el curso existen y están activos.  
**Postcondición:** El estudiante queda matriculado en el curso.

**Flujo principal:**
1. El administrador abre la página de cursos.
2. Selecciona un curso y abre el modal de matrícula.
3. Ingresa el ID del estudiante a matricular.
4. El sistema verifica que no esté ya matriculado en ese curso.
5. Crea el registro en la tabla `matriculas`.

**Flujos alternativos:**
- **A1 — Estudiante ya matriculado:** `HTTP 400`.
- **A2 — Estudiante o curso no encontrado:** `HTTP 404`.

---

## CU-10 — Ver Panel de Control

**Actor principal:** Todos los usuarios
**Precondición:** El usuario está autenticado.
**Postcondición:** Se muestran los indicadores clave actualizados.

**Flujo principal:**
1. El usuario navega a `/dashboard`.
2. El sistema calcula: total de estudiantes, total de cursos, alertas activas, distribución de riesgo.
3. Recupera las 5 alertas más recientes incluyendo score, razón y recomendación.
4. El frontend renderiza 4 tarjetas KPI con estilo clay, gráfico de torta y tarjetas de alertas enriquecidas.
5. Los datos se revalidan automáticamente al volver a enfocar la ventana del navegador.

---

## CU-11 — Registrarse como Estudiante

**Actor principal:** Estudiante (sin cuenta previa)
**Precondición:** El correo electrónico no está registrado en el sistema.
**Postcondición:** La cuenta queda creada, el perfil de estudiante generado y el usuario autenticado con JWT.

**Flujo principal:**
1. El usuario abre la pantalla de acceso y selecciona la pestaña "Registrarse".
2. Completa el formulario: nombre completo, correo, contraseña, confirmación de contraseña, escuela profesional, año de ingreso, ciclo actual, y opcionalmente DNI y teléfono.
3. El cliente valida los datos con Zod antes de enviar (contraseñas coinciden, año válido, ciclo 1–10, DNI de 8 dígitos si se ingresa).
4. El frontend envía `POST /api/v1/auth/register` con los datos del formulario.
5. El backend verifica que el correo no exista.
6. Crea el registro en `usuarios` con rol `student` y contraseña cifrada con bcrypt.
7. Crea automáticamente el perfil en `estudiantes` con código `EST{id:05d}`.
8. Genera un token JWT y lo devuelve junto con rol y nombre completo.
9. El frontend almacena el token en `localStorage` y redirige al panel de control.

**Flujos alternativos:**
- **A1 — Correo ya registrado:** el servidor devuelve `HTTP 400`. El frontend muestra un toast de error descriptivo.
- **A2 — Contraseñas no coinciden:** la validación Zod en el cliente bloquea el envío y muestra el mensaje de error inline.
- **A3 — Datos académicos inválidos:** la validación Zod en el cliente bloquea el envío con mensajes por campo.
