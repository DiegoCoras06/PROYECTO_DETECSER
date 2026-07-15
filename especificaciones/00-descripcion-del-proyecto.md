# 00 — Descripción del Proyecto

**Sistema:** DETECSER  
**Universidad:** Universidad Nacional de San Cristóbal de Huamanga (UNSCH)  
**Versión:** 1.0.0  
**Fecha:** 09 de julio de 2026  
**Estado:** Producción

---

## 1. Propósito

DETECSER es una plataforma web orientada a la **detección temprana de estudiantes en riesgo de deserción académica** en la UNSCH. Combina el registro académico diario (asistencias y calificaciones) con un motor de Aprendizaje Automático que calcula automáticamente la probabilidad de que un estudiante abandone sus estudios.

El objetivo es dar a docentes y coordinadores una herramienta concreta para identificar estudiantes vulnerables con suficiente anticipación y poder intervenir antes de que la situación sea irreversible.

---

## 2. Alcance del Sistema

DETECSER cubre los siguientes procesos:

- Gestión de cuentas de usuarios (administradores, docentes y estudiantes).
- **Registro público de estudiantes** — los estudiantes pueden crear su propia cuenta desde la pantalla de acceso sin intervención del administrador.
- Gestión de cursos y matrículas académicas.
- Registro de asistencias por parte de los docentes.
- Registro y cálculo de calificaciones.
- Predicción automática de riesgo de deserción mediante Bosque Aleatorio (Random Forest).
- Generación y gestión de alertas enriquecidas (con score, razón y recomendación).
- Exportación de reportes de estudiantes en riesgo en formato PDF y Excel.
- Panel de control con indicadores clave (KPIs) en tiempo real.

---

## 3. Actores del Sistema

| Actor | Rol en el sistema | Nivel de acceso |
|---|---|---|
| **Administrador** | Gestiona usuarios, cursos, reportes y visualiza todo el sistema | Total |
| **Docente** | Registra asistencias y calificaciones de sus cursos asignados, visualiza alertas | Parcial — solo sus cursos |
| **Estudiante** | Visualiza su propio panel de control y sus predicciones de riesgo | Solo sus propios datos |

---

## 4. Ciclo de Vida Principal

```
Docente registra asistencia o calificaciones
        ↓
API guarda en la base de datos
        ↓
Se lanza una tarea en segundo plano (no bloqueante)
        ↓
Motor de riesgo extrae 5 variables académicas del estudiante
        ↓
Modelo de Bosque Aleatorio predice probabilidad de deserción
        ↓
Se clasifica el nivel: BAJO / MEDIO / ALTO
        ↓
Se guarda la predicción en el historial
        ↓ (si nivel >= MEDIO)
Se crea una alerta automática
        ↓
El panel y el módulo de alertas reflejan el nuevo estado
```

---

## 5. Problema que Resuelve

Las universidades peruanas enfrentan tasas de deserción significativas. El problema central es que la identificación de estudiantes en riesgo suele ocurrir **demasiado tarde** — cuando el estudiante ya tomó la decisión de abandonar o su situación académica se volvió irrecuperable.

DETECSER aborda esto mediante:

- **Monitoreo continuo:** cada registro de asistencia o nota dispara una evaluación de riesgo automática.
- **Señales tempranas:** el modelo detecta patrones combinados (no solo una nota baja o unas pocas faltas aisladas) que en conjunto predicen abandono.
- **Centralización:** toda la información académica relevante está en un solo sistema, visible para docentes y coordinadores.
- **Accionabilidad:** las alertas tienen un flujo de gestión para que el personal responsable pueda registrar las acciones tomadas.

---

## 6. Contexto Tecnológico

| Capa | Tecnología principal |
|---|---|
| Frontend | React 18 + TypeScript + TailwindCSS + **shadcn/ui** (SPA) |
| Estilo visual | **Claymorfismo** — sombras coloreadas, fondos pastel, radios generosos, bordes blancos |
| Backend | FastAPI (Python 3.12) + Uvicorn ASGI |
| Base de datos | PostgreSQL 14+ con migraciones Alembic |
| Aprendizaje Automático | Bosque Aleatorio (scikit-learn) — modelo pre-entrenado |
| Reportes | ReportLab (PDF) + openpyxl (Excel) |
| Autenticación | JWT (HS256, 8 h) + bcrypt (12 rondas) + validación de expiración en cliente |

---

## 7. Glosario del Proyecto

| Término | Definición |
|---|---|
| Deserción | Abandono definitivo de los estudios universitarios por parte del estudiante |
| Nivel de riesgo | Clasificación del estudiante en `bajo`, `medio` o `alto` según la probabilidad de deserción |
| Predicción | Resultado del modelo ML: probabilidad de deserción + nivel + importancia de variables |
| Alerta | Notificación automática generada cuando el nivel es `medio` o `alto`; incluye score, razón y recomendación |
| Score de alerta | Puntaje 0–100 que indica la urgencia de la alerta (mayor = más urgente) |
| Gestionar alerta | Acción del docente/administrador que marca la alerta como atendida y registra una observación |
| Variables predictoras | Las 5 métricas académicas usadas como entrada al modelo ML |
| Imputación | Sustitución de variables faltantes por valores de referencia para no interrumpir la predicción |
| Tarea en segundo plano | Proceso asíncrono que recalcula el riesgo sin bloquear la respuesta al docente |
| JWT | Token Web JSON — credencial cifrada que autentica cada petición a la API |
| RBAC | Control de Acceso Basado en Roles — define qué puede hacer cada tipo de usuario |
| Claymorfismo | Estilo visual con sombras coloreadas gruesas, fondos pastel, bordes blancos y radios generosos |
| shadcn/ui | Biblioteca de componentes React de bajo nivel usada como base del sistema de diseño |
| PublicRoute | Componente de guarda que redirige al dashboard si el usuario ya tiene sesión activa |
| Registro público | Flujo por el que un estudiante crea su propia cuenta desde la pantalla de acceso |

---

## 8. Referencias Cruzadas

| Documento | Contenido |
|---|---|
| `01-requisitos-funcionales.md` | Lista detallada de lo que el sistema debe hacer |
| `02-requisitos-no-funcionales.md` | Rendimiento, seguridad, usabilidad y restricciones técnicas |
| `03-casos-de-uso.md` | Interacciones actor-sistema con flujos principales y alternativos |
| `04-arquitectura-del-sistema.md` | Diagramas y decisiones de diseño de la arquitectura |
| `05-diseno-de-base-de-datos.md` | Tablas, columnas, restricciones y relaciones |
| `06-especificacion-de-api.md` | Endpoints, parámetros, cuerpos y respuestas de la API REST |
| `07-diseno-de-interfaz.md` | Páginas, componentes, rutas y estado del frontend |
| `08-reglas-de-negocio.md` | Reglas que rigen el comportamiento del sistema |
| `09-plan-de-pruebas.md` | Estrategia, casos y criterios de prueba |
| `10-despliegue.md` | Variables de entorno, comandos y requisitos de infraestructura |
