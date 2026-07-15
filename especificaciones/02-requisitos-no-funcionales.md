# 02 — Requisitos No Funcionales

**Sistema:** DETECSER  
**Versión:** 1.0.0  

---

## 1. Rendimiento

### RNF-01 — Tiempo de Respuesta de la API
- Los endpoints de consulta (GET) deben responder en menos de **500 ms** bajo carga normal (hasta 50 usuarios concurrentes).
- Los endpoints de escritura (POST, PUT, PATCH) que disparan recálculo de riesgo deben responder en menos de **300 ms** — el recálculo ocurre en segundo plano y no bloquea la respuesta.

### RNF-02 — Tiempo de Predicción ML
- El canal completo de predicción (extracción de variables → escalado → inferencia) debe completarse en menos de **2 segundos** por estudiante.
- Los artefactos del modelo (`modelo.pkl`, `escalador.pkl`) se cargan en memoria una sola vez al primer uso (patrón singleton), garantizando latencia mínima en llamadas posteriores.

### RNF-03 — Generación de Reportes
- La generación de un reporte PDF o Excel para hasta 500 estudiantes en riesgo debe completarse en menos de **10 segundos**.

### RNF-04 — Carga Concurrente
- El sistema debe soportar al menos **100 usuarios concurrentes** sin degradación perceptible del servicio.
- El servidor ASGI (Uvicorn con workers múltiples) permite concurrencia nativa mediante corutinas asíncronas.

---

## 2. Seguridad

### RNF-05 — Autenticación sin Estado
- Toda petición autenticada debe incluir un token JWT en el encabezado `Authorization: Bearer <token>`.
- El servidor **no mantiene sesiones** — la validación es puramente por token.
- Los tokens expiran a las **8 horas** (configurable).

### RNF-06 — Cifrado de Contraseñas
- Las contraseñas se almacenan exclusivamente como hash bcrypt con **12 rondas**.
- Nunca se almacena ni se transmite una contraseña en texto plano.

### RNF-07 — Protección contra Fuerza Bruta
- Tras **5 intentos de inicio de sesión fallidos consecutivos**, la cuenta se bloquea por **15 minutos**.
- Los valores son configurables mediante variables de entorno.

### RNF-08 — Control de Acceso Basado en Roles (RBAC)
- Cada endpoint valida el rol del usuario en el servidor.
- El frontend aplica restricciones visuales (ocultar rutas/botones), pero la autorización real siempre la realiza el backend.
- Un usuario no puede acceder a datos de otro usuario de igual o mayor privilegio.

### RNF-09 — Gestión de Secretos
- Todos los secretos (clave JWT, contraseña de base de datos) se gestionan exclusivamente por variables de entorno.
- El archivo `.env` está excluido del repositorio mediante `.gitignore`.
- En producción, `CLAVE_SECRETA` debe tener al menos 32 caracteres aleatorios.

### RNF-10 — CORS Controlado
- El servidor permite peticiones únicamente desde los orígenes configurados en `ORIGENES_PERMITIDOS`.
- En producción, esta variable debe contener exclusivamente el dominio del frontend desplegado.

---

## 3. Disponibilidad y Fiabilidad

### RNF-11 — Disponibilidad Objetivo
- El sistema debe estar disponible el **99%** del tiempo durante el semestre académico activo.
- Las tareas de mantenimiento deben programarse fuera del horario de clases.

### RNF-12 — Consistencia de Datos
- Todas las operaciones de escritura que afecten múltiples tablas (ej: guardar asistencias + lanzar recálculo) usan transacciones de base de datos.
- Si una operación falla, la transacción se revierte completamente.

### RNF-13 — Tolerancia a Fallos del Modelo ML
- Si los artefactos del modelo no existen, el servidor lanza un error descriptivo con instrucciones de solución al arrancar.
- Si un estudiante no tiene datos suficientes, se aplica imputación por medianas para garantizar que la predicción siempre pueda ejecutarse.

---

## 4. Mantenibilidad

### RNF-14 — Migraciones de Base de Datos
- Todos los cambios de esquema se gestionan mediante Alembic.
- No se realizan modificaciones manuales directas en la base de datos de producción.

### RNF-15 — Versionado del Modelo ML
- Cada artefacto de modelo incluye una versión registrada (ej: `bosque-v1.0.0`).
- Cada predicción almacena la versión del modelo que la generó, permitiendo trazabilidad.

### RNF-16 — Separación de Responsabilidades
- El backend y el frontend son proyectos independientes que se comunican exclusivamente por la API REST.
- El módulo ML es independiente del resto del backend — puede reentrenarse y reemplazarse sin modificar los enrutadores.

### RNF-17 — Configuración Externalizada
- Todos los parámetros de entorno (URL de base de datos, clave secreta, orígenes CORS, umbrales de bloqueo) son configurables sin modificar el código fuente.

---

## 5. Usabilidad

### RNF-18 — Interfaz Responsiva
- La interfaz debe funcionar correctamente en navegadores de escritorio modernos (Chrome, Firefox, Edge).
- La barra lateral de navegación se adapta al rol del usuario (solo muestra las opciones permitidas).

### RNF-19 — Retroalimentación al Usuario
- Toda operación exitosa muestra una notificación de confirmación (toast verde).
- Todo error muestra una notificación descriptiva (toast rojo) con el motivo del fallo.
- Los estados de carga (fetching, submitting) se indican con indicadores visuales (spinner).

### RNF-20 — Navegación Protegida
- Las rutas privadas redirigen automáticamente al inicio de sesión si el usuario no está autenticado.
- Si el token expira durante una sesión activa, la próxima petición redirige al inicio de sesión sin que el usuario pierda trabajo no guardado.

---

## 6. Portabilidad e Instalación

### RNF-21 — Independencia del Sistema Operativo
- El backend puede ejecutarse en cualquier sistema operativo con Python 3.11+ y acceso a PostgreSQL.
- El frontend compilado es un conjunto de archivos estáticos que puede servirse con cualquier servidor web (Nginx, Apache, Caddy).

### RNF-22 — Requisitos Mínimos del Entorno

| Componente | Versión mínima |
|---|---|
| Python | 3.11 |
| PostgreSQL | 14 |
| Node.js | 18 |
| npm | 9 |

### RNF-23 — Artefactos ML Pre-generados
- El repositorio incluye los artefactos `modelo.pkl` y `escalador.pkl` pre-entrenados.
- Si necesitan regenerarse, el comando `python -m ml.entrenamiento` es suficiente.

---

## 7. Escalabilidad

### RNF-24 — Arquitectura Asíncrona
- El backend usa I/O completamente asíncrono (FastAPI + asyncpg + SQLAlchemy async), lo que permite escalar verticalmente sin cambios de arquitectura.

### RNF-25 — Separación de Cargas
- El recálculo de riesgo (operación intensiva en I/O y cómputo) se ejecuta en tareas en segundo plano, desacoplando la latencia percibida por el usuario de la carga de procesamiento.
