# Especificaciones del Sistema DETECSER

**Sistema:** DETECSER — Detección Temprana de Riesgo de Deserción Estudiantil
**Universidad:** Universidad Nacional de San Cristóbal de Huamanga (UNSCH)
**Versión:** 1.1.0
**Última actualización:** Julio 2026

---

## Contenido de esta carpeta

| Archivo | Descripción | Estado |
|---|---|---|
| `00-descripcion-del-proyecto.md` | Propósito, alcance, actores, ciclo de vida y contexto tecnológico | Actualizado v1.1 |
| `01-requisitos-funcionales.md` | RF-01 a RF-11 con criterios de aceptación | Actualizado v1.1 |
| `02-requisitos-no-funcionales.md` | Rendimiento, seguridad, disponibilidad, mantenibilidad y escalabilidad | Sin cambios |
| `03-casos-de-uso.md` | CU-01 a CU-11 con flujos principales y alternativos | Actualizado v1.1 |
| `04-arquitectura-del-sistema.md` | Diagrama de capas, componentes, estructura de directorios, decisiones de diseño | Actualizado v1.1 |
| `05-diseno-de-base-de-datos.md` | 7 tablas con columnas, restricciones, relaciones y datos de prueba | Actualizado v1.1 |
| `06-especificacion-de-api.md` | Todos los endpoints con parámetros, cuerpos y respuestas | Actualizado v1.1 |
| `07-diseno-de-interfaz.md` | Sistema clay, componentes shadcn/ui, rutas, guardas, estado, paleta | Reescrito v1.1 |
| `08-reglas-de-negocio.md` | RN-01 a RN-15 | Actualizado v1.1 |
| `09-plan-de-pruebas.md` | Casos de prueba PT-AUTH, PT-RUTA, PT-RBAC, PT-RN, PT-UI y criterios de aceptación | Actualizado v1.1 |
| `10-despliegue.md` | Variables de entorno, comandos, dependencias nuevas y checklist | Actualizado v1.1 |

---

## Resumen de cambios v1.0 → v1.1

| Área | Cambio |
|---|---|
| **Registro público** | `POST /auth/register` — estudiantes se crean su propia cuenta desde la pantalla de login |
| **Alertas enriquecidas** | Tabla `alerts` con columnas `score` (0–100), `reason` y `recommendation` |
| **Sistema de diseño** | shadcn/ui + Claymorfismo (sombras coloreadas, fondos pastel, bordes blancos) |
| **Guardas de ruta** | `PublicRoute` nuevo — redirige al dashboard si ya hay sesión activa |
| **Validación JWT cliente** | `authStore` decodifica `exp` al arrancar — evita entrar con tokens expirados |
| **Cierre de sesión** | Usa `window.location.href` para recarga completa y evitar condiciones de carrera |
| **Datos de prueba** | `seed_data.py` con 4 perfiles de riesgo (bueno/promedio/risky/critico), 11 estudiantes |
| **Nuevas RN** | RN-13 (registro público), RN-14 (validación JWT cliente), RN-15 (logout) |
| **Nuevos RF** | RF-11 (registro público de estudiantes) |
| **Nuevos CU** | CU-11 (registrarse como estudiante) |

---

## Orden de lectura recomendado

1. `00-descripcion-del-proyecto.md` — visión general
2. `01-requisitos-funcionales.md` — qué debe hacer el sistema
3. `04-arquitectura-del-sistema.md` — cómo está construido
4. `05-diseno-de-base-de-datos.md` — cómo se almacenan los datos
5. `06-especificacion-de-api.md` — cómo se comunican frontend y backend
6. `07-diseno-de-interfaz.md` — cómo se ve y funciona la UI
7. `08-reglas-de-negocio.md` — las reglas que gobiernan la lógica
8. `10-despliegue.md` — cómo instalarlo y ejecutarlo

---

## Glosario Rápido (Español → Inglés del código fuente)

| Término en la documentación | Nombre en el código fuente |
|---|---|
| Estudiante | student |
| Docente | teacher |
| Curso | course |
| Matrícula | enrollment |
| Asistencia | attendance |
| Calificación / Nota | grade |
| Alerta | alert |
| Panel de control | dashboard |
| Reporte | report |
| Predicción de riesgo | risk prediction |
| Score de alerta | score |
| Razón de alerta | reason |
| Recomendación | recommendation |
| Bajo / Medio / Alto | low / medium / high |
| Presente / Ausente / Tardanza | present / absent / late |
| Administrador | admin |
| Tasa de asistencia | attendance_rate |
| Promedio de notas | grade_average |
| Cursos desaprobados | failed_courses |
| Racha de ausencias | absent_streak |
| Completitud de tareas | task_completion |
| Claymorfismo | clay morphism (estilo visual) |

---

*Documentación del proyecto DETECSER v1.1.0 — Universidad Nacional de San Cristóbal de Huamanga — Ayacucho, Perú — 2026.*

---

## Contenido de esta carpeta

Esta carpeta contiene la documentación completa de diseño y especificación del sistema DETECSER, organizada en 11 documentos independientes. Cada archivo cubre un aspecto específico del sistema.

| Archivo | Descripción |
|---|---|
| `00-descripcion-del-proyecto.md` | Propósito, alcance, actores, ciclo de vida y contexto tecnológico |
| `01-requisitos-funcionales.md` | Los 10 requisitos funcionales con criterios de aceptación |
| `02-requisitos-no-funcionales.md` | Rendimiento, seguridad, disponibilidad, mantenibilidad y escalabilidad |
| `03-casos-de-uso.md` | 10 casos de uso con flujos principales y alternativos |
| `04-arquitectura-del-sistema.md` | Diagrama de capas, componentes del backend, módulos ML y reportes |
| `05-diseno-de-base-de-datos.md` | 7 tablas con columnas, tipos, restricciones y relaciones |
| `06-especificacion-de-api.md` | Todos los endpoints con parámetros, cuerpos y respuestas |
| `07-diseno-de-interfaz.md` | Páginas, componentes, rutas, estado y paleta de colores |
| `08-reglas-de-negocio.md` | 12 reglas que rigen el comportamiento del sistema |
| `09-plan-de-pruebas.md` | Casos de prueba por módulo y criterios de aceptación |
| `10-despliegue.md` | Variables de entorno, comandos y lista de verificación |

---

## Orden de lectura recomendado

Para entender el sistema desde cero:

1. `00-descripcion-del-proyecto.md` — visión general
2. `01-requisitos-funcionales.md` — qué debe hacer
3. `04-arquitectura-del-sistema.md` — cómo está construido
4. `05-diseno-de-base-de-datos.md` — cómo se almacenan los datos
5. `06-especificacion-de-api.md` — cómo se comunican frontend y backend
6. `08-reglas-de-negocio.md` — las reglas que gobiernan la lógica
7. `10-despliegue.md` — cómo instalarlo y ejecutarlo

---

## Glosario Rápido (Español → Inglés del código fuente)

| Término en la documentación | Nombre en el código fuente |
|---|---|
| Estudiante | student |
| Docente | teacher |
| Curso | course |
| Matrícula | enrollment |
| Asistencia | attendance |
| Calificación / Nota | grade |
| Alerta | alert |
| Panel de control | dashboard |
| Reporte | report |
| Predicción de riesgo | risk prediction |
| Nivel bajo / medio / alto | low / medium / high |
| Presente / Ausente / Tardanza | present / absent / late |
| Administrador | admin |
| Tasa de asistencia | attendance_rate |
| Promedio de notas | grade_average |
| Cursos desaprobados | failed_courses |
| Racha de ausencias | absent_streak |
| Completitud de tareas | task_completion |

---

*Documentación generada a partir del análisis del código fuente de DETECSER v1.0.0.*  
*Universidad Nacional de San Cristóbal de Huamanga — Ayacucho, Perú — 2026.*
