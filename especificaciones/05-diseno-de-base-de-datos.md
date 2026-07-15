# 05 — Diseño de Base de Datos

**Sistema:** DETECSER  
**Versión:** 1.0.0  
**Motor:** PostgreSQL 14+  
**Migraciones:** Alembic  

---

## 1. Diagrama Entidad-Relación

```
usuarios ──1──── estudiantes ──N──── matriculas ──N──── cursos
   │                  │                                    │
   │                  ├──N──── asistencias ───────────────┘
   │                  ├──N──── calificaciones ────────────┘
   │                  ├──N──── predicciones_riesgo
   │                  └──N──── alertas
   └──N──── cursos (id_docente FK)
```

**Cardinalidades:**
- Un `usuario` puede tener a lo sumo un `estudiante` (relación 1:1).
- Un `usuario` docente puede tener N `cursos` asignados.
- Un `estudiante` puede tener N `matriculas`, N `asistencias`, N `calificaciones`, N `predicciones_riesgo` y N `alertas`.
- Un `curso` puede tener N `matriculas`, N `asistencias` y N `calificaciones`.

---

## 2. Especificación de Tablas

### 2.1 Tabla `usuarios`

Almacena todas las cuentas del sistema independientemente del rol.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `correo` | VARCHAR(255) | ÚNICO, NO NULO, ÍNDICE | Correo electrónico de acceso |
| `contrasena_hash` | VARCHAR(255) | NO NULO | Contraseña cifrada con bcrypt (12 rondas) |
| `nombre_completo` | VARCHAR(255) | NO NULO | Nombre completo del usuario |
| `rol` | VARCHAR(20) | NO NULO | `admin`, `teacher`, `student` |
| `activo` | BOOLEANO | POR DEFECTO TRUE | Estado de la cuenta |
| `intentos_fallidos` | ENTERO | POR DEFECTO 0 | Contador de intentos de login fallidos |
| `bloqueado_hasta` | TIMESTAMP | NULABLE | Fin del bloqueo temporal de la cuenta |
| `creado_en` | TIMESTAMP | POR DEFECTO NOW() | Fecha y hora de creación |

---

### 2.2 Tabla `estudiantes`

Extiende la cuenta de usuario con información académica del estudiante.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `id_usuario` | ENTERO | FK→usuarios, ÚNICO, NO NULO | Vínculo con la cuenta de usuario |
| `codigo` | VARCHAR(20) | ÚNICO, NO NULO | Código estudiantil (formato `EST00001`) |
| `escuela` | VARCHAR(255) | NO NULO | Nombre de la escuela profesional |
| `anio_ingreso` | ENTERO | NO NULO | Año de admisión |
| `ciclo_actual` | ENTERO | POR DEFECTO 1 | Ciclo académico en curso |
| `dni` | VARCHAR(15) | NULABLE | Documento nacional de identidad |
| `telefono` | VARCHAR(20) | NULABLE | Número de teléfono |

---

### 2.3 Tabla `cursos`

Representa las asignaturas académicas del semestre.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `codigo` | VARCHAR(20) | ÚNICO, NO NULO | Código del curso (ej: `INF-301`) |
| `nombre` | VARCHAR(255) | NO NULO | Nombre completo del curso |
| `creditos` | ENTERO | NO NULO | Número de créditos académicos |
| `semestre` | VARCHAR(20) | NO NULO | Semestre académico (ej: `2026-I`) |
| `id_docente` | ENTERO | FK→usuarios, NULABLE | Docente responsable |
| `activo` | BOOLEANO | POR DEFECTO TRUE | Estado del curso |
| `creado_en` | TIMESTAMP | POR DEFECTO NOW() | Fecha de creación |

---

### 2.4 Tabla `matriculas`

Registra la inscripción de estudiantes en cursos.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `id_estudiante` | ENTERO | FK→estudiantes, NO NULO | Estudiante matriculado |
| `id_curso` | ENTERO | FK→cursos, NO NULO | Curso en que se matricula |
| `estado` | VARCHAR(20) | POR DEFECTO `active` | `active`, `withdrawn`, `completed` |
| `matriculado_en` | TIMESTAMP | POR DEFECTO NOW() | Fecha y hora de matrícula |

**Restricción única:** `UNIQUE(id_estudiante, id_curso)` — un estudiante no puede matricularse dos veces en el mismo curso.

---

### 2.5 Tabla `asistencias`

Registra la presencia o ausencia en cada clase.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `id_estudiante` | ENTERO | FK→estudiantes, NO NULO | Estudiante evaluado |
| `id_curso` | ENTERO | FK→cursos, NO NULO | Curso de la clase |
| `fecha` | DATE | NO NULO | Fecha de la clase |
| `estado` | VARCHAR(20) | NO NULO | `present`, `absent`, `late` |
| `registrado_por` | ENTERO | FK→usuarios, NULABLE | Docente que registró |
| `creado_en` | TIMESTAMP | POR DEFECTO NOW() | Fecha de creación del registro |

**Restricción única:** `UNIQUE(id_estudiante, id_curso, fecha)` — un registro por estudiante, curso y fecha.

---

### 2.6 Tabla `calificaciones`

Almacena las tres notas de un estudiante en un curso.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `id_estudiante` | ENTERO | FK→estudiantes, NO NULO | Estudiante calificado |
| `id_curso` | ENTERO | FK→cursos, NO NULO | Curso de las notas |
| `parcial1` | FLOAT | NULABLE | Nota del primer parcial (0–20) |
| `parcial2` | FLOAT | NULABLE | Nota del segundo parcial (0–20) |
| `examen_final` | FLOAT | NULABLE | Nota del examen final (0–20) |
| `promedio` | FLOAT | NULABLE | Calculado automáticamente cuando las 3 notas existen |
| `aprobado` | BOOLEANO | NULABLE | `true` si promedio >= 11 |
| `registrado_por` | ENTERO | FK→usuarios, NULABLE | Docente que ingresó las notas |
| `actualizado_en` | TIMESTAMP | POR DEFECTO NOW(), ON UPDATE | Última modificación |

**Restricción única:** `UNIQUE(id_estudiante, id_curso)` — un registro de notas por estudiante y curso.

**Fórmula del promedio:**
```
promedio = parcial1 × 0.30 + parcial2 × 0.30 + examen_final × 0.40
aprobado = (promedio >= 11)
```
Solo se calcula cuando las tres notas están presentes. Si falta alguna, `promedio` y `aprobado` son nulos.

---

### 2.7 Tabla `predicciones_riesgo`

Historial de predicciones de deserción del modelo ML.

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `id_estudiante` | ENTERO | FK→estudiantes, NO NULO | Estudiante evaluado |
| `probabilidad` | FLOAT | NO NULO | Probabilidad de deserción (0.0–1.0) |
| `nivel_riesgo` | VARCHAR(10) | NO NULO | `low`, `medium`, `high` |
| `tasa_asistencia` | FLOAT | NO NULO | Variable usada en la predicción |
| `promedio_notas` | FLOAT | NO NULO | Variable usada en la predicción |
| `cursos_desaprobados` | ENTERO | NO NULO | Variable usada en la predicción |
| `importancia_variables` | JSON | NO NULO | Peso de cada variable en el modelo |
| `version_modelo` | VARCHAR(50) | NO NULO | Versión del modelo (ej: `rf-v1.0.0`) |
| `predicho_en` | TIMESTAMP | POR DEFECTO NOW() | Fecha y hora de la predicción |

---

### 2.8 Tabla `alertas`

Notificaciones automáticas de riesgo medio o alto. **Ampliada con campos de contexto clínico.**

| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | ENTERO | PK, autoincremento | Identificador único |
| `id_estudiante` | ENTERO | FK→estudiantes, NO NULO | Estudiante en riesgo |
| `nivel_riesgo` | VARCHAR(10) | NO NULO | `medium` o `high` |
| `mensaje` | TEXT | NO NULO | Descripción breve de la alerta |
| `score` | ENTERO | NULABLE | Puntuación de urgencia 0–100 (mayor = más urgente) |
| `reason` | TEXT | NULABLE | Razón detallada del riesgo detectado (ej: "Baja asistencia 55% y cursos desaprobados") |
| `recommendation` | TEXT | NULABLE | Acción recomendada al responsable (ej: "Contactar al estudiante para intervención académica") |
| `gestionada` | BOOLEANO | POR DEFECTO FALSE | Indica si fue atendida |
| `observacion` | TEXT | NULABLE | Comentario libre del responsable al gestionar |
| `gestionada_por` | ENTERO | FK→usuarios, NULABLE | Usuario que gestionó la alerta |
| `gestionada_en` | TIMESTAMP | NULABLE | Fecha y hora de gestión |
| `creada_en` | TIMESTAMP | POR DEFECTO NOW() | Fecha de creación |

> **Nota:** Los campos `score`, `reason` y `recommendation` se rellenan automáticamente por el módulo `seed_data.py` durante la carga de datos de prueba, y pueden extenderse al motor de riesgo en producción para contextualizar cada alerta con información accionable.

---

## 3. Enumeraciones del Dominio

```
Rol de usuario (UserRole):
  admin     → administrador del sistema
  teacher   → docente
  student   → estudiante

Estado de asistencia (AttendanceStatus):
  present   → presente
  absent    → ausente
  late      → tardanza

Nivel de riesgo (RiskLevel):
  low       → probabilidad < 0.40
  medium    → probabilidad 0.40–0.69
  high      → probabilidad >= 0.70

Estado de matrícula (EnrollmentStatus):
  active    → cursando la asignatura
  withdrawn → retirado del curso
  completed → curso completado
```

---

## 4. Índices y Restricciones de Integridad

| Tabla | Índice / Restricción | Tipo |
|---|---|---|
| `usuarios` | `correo` | ÚNICO + ÍNDICE |
| `estudiantes` | `id_usuario` | ÚNICO |
| `estudiantes` | `codigo` | ÚNICO |
| `cursos` | `codigo` | ÚNICO |
| `matriculas` | `(id_estudiante, id_curso)` | ÚNICO |
| `asistencias` | `(id_estudiante, id_curso, fecha)` | ÚNICO |
| `calificaciones` | `(id_estudiante, id_curso)` | ÚNICO |

---

## 5. Datos de Prueba (`seed_data.py`)

El script `backend/app/seed_data.py` carga datos representativos con **4 perfiles de riesgo**:

| Perfil | Nivel | Score | Asistencia aprox. | Notas aprox. | Estudiantes de ejemplo |
|---|---|---|---|---|---|
| `bueno` | bajo | 5–25 | ~92% | 14–19.5 | Ana Quispe, María Curi, Sofía Ramos |
| `promedio` | medio | 30–55 | ~75% | 10.5–14.5 | Luis Huamán, Carlos Ñahui, Miguel Ttito |
| `risky` | alto | 60–79 | ~55% | 6–11 | Rosa Ccaico, Elena Vargas |
| `critico` | alto | 80–95 | ~40% | 2–7.5 | Jhonatan Palomino, Diego Cárdenas |

Credenciales cargadas por el seed:

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@unsch.edu.pe` | `Admin2026!` |
| Docente | `docente@unsch.edu.pe` | `Docente2026!` |
| Estudiante demo | `estudiante@unsch.edu.pe` | `Est2026!` |

Para ejecutar el seed (requiere BD reiniciada primero):
```bash
cd backend
python reset_db.py
python -m app.seed_data
```

## 6. Migraciones con Alembic

- La migración inicial crea todas las tablas base.
- Los campos `score`, `reason` y `recommendation` de `alertas` se añadieron mediante `reset_db.py` (reinicio del esquema en desarrollo).
- Para aplicar migraciones en producción: `alembic upgrade head`
- Para crear una nueva migración tras cambios en modelos: `alembic revision --autogenerate -m "descripcion"`
- Para revertir un paso: `alembic downgrade -1`
