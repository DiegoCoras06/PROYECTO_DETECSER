# 06 — Especificación de API

**Sistema:** DETECSER  
**Versión:** 1.0.0  
**Base URL:** `/api/v1`  
**Autenticación:** Bearer Token JWT en el encabezado `Authorization`  
**Formato:** JSON (entrada y salida)  
**Documentación interactiva:** `http://localhost:8000/docs`

---

## Códigos de Respuesta Generales

| Código | Significado |
|---|---|
| `200 OK` | Consulta exitosa |
| `201 Created` | Recurso creado exitosamente |
| `400 Bad Request` | Datos inválidos o duplicados |
| `401 Unauthorized` | Token ausente, inválido o expirado |
| `403 Forbidden` | Rol insuficiente o acceso a datos ajenos |
| `404 Not Found` | Recurso no encontrado |
| `423 Locked` | Cuenta bloqueada por intentos fallidos |

---

## 1. Autenticación — `/auth`

### POST `/auth/login`
Autentica al usuario y devuelve un JWT.

**Roles:** Público (sin token)

**Cuerpo:**
```json
{
  "email": "admin@unsch.edu.pe",
  "password": "Admin2026!"
}
```

**Respuesta 200:**
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "role": "admin",
  "full_name": "Administrador DETECSER"
}
```

**Errores:** `401` credenciales incorrectas · `403` cuenta desactivada · `423` cuenta bloqueada

---

### POST `/auth/register`  *(nuevo)*
Registro público exclusivo para estudiantes. Crea la cuenta y el perfil de estudiante, y devuelve un JWT de inmediato.

**Roles:** Público (sin token)

**Cuerpo:**
```json
{
  "email": "nuevo@unsch.edu.pe",
  "password": "MiClave2026",
  "full_name": "Juan Pérez Quispe",
  "school_name": "Ingeniería de Sistemas",
  "admission_year": 2023,
  "current_cycle": 4,
  "dni": "12345678",
  "phone": "987654321"
}
```

> `dni` y `phone` son opcionales. `school_name`, `admission_year` y `current_cycle` tienen valores por defecto si se omiten.

**Respuesta 201:**
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "role": "student",
  "full_name": "Juan Pérez Quispe"
}
```

**Errores:** `400` correo ya registrado

---

### GET `/auth/me`
Devuelve el perfil del usuario autenticado.

**Roles:** Todos

**Respuesta 200:**
```json
{
  "id": 1,
  "email": "admin@unsch.edu.pe",
  "full_name": "Administrador DETECSER",
  "role": "admin",
  "is_active": true,
  "created_at": "2026-01-15T08:00:00"
}
```

---

## 2. Usuarios — `/usuarios`

### GET `/usuarios`
Lista todos los usuarios del sistema.

**Roles:** admin

**Respuesta 200:** Array de objetos `UsuarioSalida`.

---

### POST `/usuarios`
Crea un nuevo usuario. Si el rol es `student`, también crea su perfil de estudiante.

**Roles:** admin

**Cuerpo:**
```json
{
  "email": "juan.perez@unsch.edu.pe",
  "password": "Contrasena2026",
  "full_name": "Juan Pérez Quispe",
  "role": "student"
}
```

**Respuesta 201:** Objeto `UsuarioSalida`.  
**Error 400:** Correo ya registrado.

---

### PATCH `/usuarios/{id}/toggle`
Activa o desactiva una cuenta de usuario.

**Roles:** admin  
**Respuesta 200:** Objeto `UsuarioSalida` con `is_active` actualizado.

---

## 3. Estudiantes — `/estudiantes`

### GET `/estudiantes`
Lista todos los estudiantes con su último nivel de riesgo.

**Roles:** admin, teacher  
**Parámetros de consulta opcionales:** `?buscar=nombre_o_codigo` · `?nivel_riesgo=high`

**Respuesta 200:** Array de objetos `EstudianteSalida`.

---

### GET `/estudiantes/{id}`
Devuelve el detalle de un estudiante.

**Roles:** admin, teacher; student (solo el propio)  
**Respuesta 200:** Objeto `EstudianteSalida`.  
**Error 404:** Estudiante no encontrado. · **Error 403:** Acceso denegado.

---

### GET `/estudiantes/{id}/historial`
Devuelve el historial completo del estudiante.

**Roles:** admin, teacher; student (solo el propio)

**Respuesta 200:**
```json
{
  "estudiante": { "id": 3, "codigo": "EST00003", "full_name": "María López", "..." : "..." },
  "asistencias": [{ "fecha": "2026-05-10", "estado": "present", "id_curso": 2 }],
  "calificaciones": [{ "parcial1": 15.0, "parcial2": 13.5, "examen_final": 14.0, "promedio": 14.2 }],
  "tasa_asistencia": 0.87
}
```

---

## 4. Cursos — `/cursos`

### GET `/cursos`
Lista los cursos. El docente solo ve los suyos.

**Roles:** Todos  
**Respuesta 200:** Array de objetos `CursoSalida`.

---

### POST `/cursos`
Crea un nuevo curso.

**Roles:** admin, teacher

**Cuerpo:**
```json
{
  "code": "INF-401",
  "name": "Estructuras de Datos",
  "credits": 4,
  "semester": "2026-I",
  "teacher_id": 5
}
```

**Respuesta 201:** Objeto `CursoSalida`.  
**Error 400:** Código de curso duplicado.

---

### POST `/cursos/{id}/matricular`
Matricula un estudiante en el curso.

**Roles:** admin

**Cuerpo:** `{ "student_id": 12 }`

**Respuesta 201:** Objeto `MatriculaSalida`.  
**Error 400:** Estudiante ya matriculado.

---

## 5. Seguimiento — `/seguimiento`

### POST `/seguimiento/asistencias`
Registro masivo de asistencia para un curso y fecha.

**Roles:** admin, teacher

**Cuerpo:**
```json
{
  "course_id": 2,
  "date": "2026-07-09",
  "records": [
    { "student_id": 3, "status": "present" },
    { "student_id": 4, "status": "absent" },
    { "student_id": 5, "status": "late" }
  ]
}
```

**Respuesta 201:** Array de objetos `AsistenciaSalida`.  
**Efecto secundario:** Dispara recálculo de riesgo en segundo plano para cada estudiante.

---

### GET `/seguimiento/asistencias`
Consulta las asistencias de un curso en una fecha.

**Roles:** admin, teacher  
**Parámetros:** `?course_id=2&date=2026-07-09`  
**Respuesta 200:** Array de objetos `AsistenciaSalida`.

---

### GET `/seguimiento/calificaciones/{id_est}/{id_cur}`
Obtiene (o crea vacío) el registro de notas de un estudiante en un curso.

**Roles:** admin, teacher  
**Respuesta 200:** Objeto `CalificacionSalida`.

---

### PUT `/seguimiento/calificaciones/{id_est}/{id_cur}`
Actualiza las notas. Calcula el promedio si las tres están presentes.

**Roles:** admin, teacher

**Cuerpo:**
```json
{
  "partial1": 14.0,
  "partial2": 12.5,
  "final_exam": 15.0
}
```

**Respuesta 200:** Objeto `CalificacionSalida` con promedio calculado.  
**Efecto secundario:** Dispara recálculo de riesgo en segundo plano.

---

## 6. Riesgo — `/riesgo`

### POST `/riesgo/calcular/{id_estudiante}`
Calcula y guarda una predicción de riesgo manualmente.

**Roles:** admin, teacher

**Respuesta 201:**
```json
{
  "id": 45,
  "student_id": 3,
  "probability": 0.7312,
  "risk_level": "high",
  "attendance_rate": 0.61,
  "grade_average": 9.5,
  "failed_courses": 2,
  "feature_importances": {
    "attendance_rate": 0.3401,
    "grade_average": 0.2988,
    "failed_courses": 0.2103,
    "absent_streak": 0.1012,
    "task_completion": 0.0496
  },
  "model_version": "rf-v1.0.0",
  "predicted_at": "2026-07-09T14:35:22"
}
```

---

### GET `/riesgo/predicciones/{id_estudiante}`
Historial de predicciones de un estudiante.

**Roles:** admin, teacher; student (solo el propio)  
**Respuesta 200:** Array de objetos `PrediccionRiesgoSalida`.

---

## 7. Alertas — `/alertas`

### GET `/alertas`
Lista alertas con filtros opcionales.

**Roles:** admin, teacher  
**Parámetros opcionales:** `?is_managed=false` · `?risk_level=high`  
**Respuesta 200:** Array de objetos `AlertaSalida`.

---

### PATCH `/alertas/{id}/gestionar`
Marca una alerta como gestionada.

**Roles:** admin, teacher

**Cuerpo:**
```json
{ "observation": "Se coordinó tutoría con el estudiante el 10/07/2026." }
```

**Respuesta 200:** Objeto `AlertaSalida` con `is_managed: true`.

---

## 8. Panel — `/panel`

### GET `/panel/resumen`
Devuelve los KPIs del sistema.

**Roles:** admin, teacher

**Respuesta 200:**
```json
{
  "total_students": 11,
  "total_courses": 3,
  "active_alerts": 7,
  "risk_distribution": { "low": 4, "medium": 3, "high": 4 },
  "recent_alerts": [
    {
      "id": 5,
      "student_name": "Jhonatan Palomino Cárdenas",
      "risk_level": "high",
      "message": "Riesgo alto de deserción detectado...",
      "score": 88,
      "reason": "Asistencia crítica (40.3%) y bajo rendimiento académico generalizado",
      "recommendation": "Derivar a tutoría académica urgente y contactar a la familia",
      "is_managed": false,
      "created_at": "2026-07-09T10:22:00"
    }
  ]
}
```

---

## 9. Reportes — `/reportes`

### GET `/reportes/en-riesgo`
Descarga reporte de estudiantes con nivel medio o alto.

**Roles:** admin, teacher  
**Parámetros:** `?format=pdf` o `?format=xlsx`

**Respuesta exitosa:** Archivo binario con `Content-Disposition: attachment`.  
**Error 404:** No hay estudiantes en riesgo.

---

## Esquemas de Objetos de Salida

### `UsuarioSalida`
```json
{ "id": 1, "email": "...", "full_name": "...", "role": "admin", "is_active": true, "created_at": "..." }
```

### `EstudianteSalida`
```json
{
  "id": 3, "user_id": 7, "code": "EST00003",
  "school_name": "Ingeniería de Sistemas",
  "admission_year": 2023, "current_cycle": 4,
  "latest_risk_level": "high"
}
```

### `AlertaSalida` *(ampliada)*
```json
{
  "id": 5,
  "student_id": 3,
  "student_name": "Rosa Ccaico Flores",
  "risk_level": "high",
  "message": "Riesgo alto de deserción detectado. Se recomienda intervención inmediata.",
  "score": 72,
  "reason": "Baja asistencia (55%) y cursos desaprobados",
  "recommendation": "Contactar al estudiante para intervención académica urgente",
  "is_managed": false,
  "observation": null,
  "created_at": "2026-07-09T10:22:00"
}
```

### `PrediccionRiesgoSalida`
```json
{
  "id": 45, "student_id": 3,
  "probability": 0.7312, "risk_level": "high",
  "attendance_rate": 0.61, "grade_average": 9.5, "failed_courses": 2,
  "feature_importances": {
    "attendance_rate": 0.3401, "grade_average": 0.2988,
    "failed_courses": 0.2103, "absent_streak": 0.1012, "task_completion": 0.0496
  },
  "model_version": "rf-v1.0.0",
  "predicted_at": "2026-07-09T14:35:22"
}
```
