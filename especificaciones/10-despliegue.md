# 10 — Despliegue

**Sistema:** DETECSER
**Versión:** 1.1.0

---

## 1. Requisitos del Entorno

| Componente | Versión mínima | Notas |
|---|---|---|
| Python | 3.11 | Requerido para sintaxis de tipos moderna |
| PostgreSQL | 14 | Motor de base de datos principal |
| Node.js | 18 | Para compilar el frontend |
| npm | 9 | Gestor de paquetes del frontend |
| Git | 2.x | Control de versiones |

---

## 2. Variables de Entorno — Backend

Archivo: `backend/.env`

| Variable | Descripción | Valor por defecto (desarrollo) |
|---|---|---|
| `DATABASE_URL` | Cadena de conexión PostgreSQL async | `postgresql+asyncpg://postgres:postgres@localhost:5432/detecser_db` |
| `SECRET_KEY` | Clave de firma JWT | `change-this-to-a-long-random-string` |
| `ALGORITHM` | Algoritmo de firma | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duración del token en minutos | `480` (8 horas) |
| `CORS_ORIGINS` | Orígenes CORS permitidos (separados por coma) | `http://localhost:5173` |
| `MAX_FAILED_LOGINS` | Intentos antes del bloqueo de cuenta | `5` |
| `LOCKOUT_MINUTES` | Duración del bloqueo | `15` |

> **Producción:** `SECRET_KEY` debe ser una cadena aleatoria de mínimo 32 caracteres:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

---

## 3. Variables de Entorno — Frontend

Archivo: `frontend/.env`

| Variable | Descripción | Valor por defecto (desarrollo) |
|---|---|---|
| `VITE_API_URL` | URL base de la API REST | `http://localhost:8000/api/v1` |

En producción:
```
VITE_API_URL=https://api.detecser.unsch.edu.pe/api/v1
```

---

## 4. Preparación de la Base de Datos

```bash
# 1. Crear la base de datos en PostgreSQL
psql -U postgres -c "CREATE DATABASE detecser_db;"

# 2. Aplicar migraciones de esquema
cd backend
alembic upgrade head
```

> Si las tablas ya existen y se agregaron columnas nuevas (ej: `score`, `reason`, `recommendation` en `alerts`), usar `reset_db.py` en desarrollo:
> ```bash
> python reset_db.py
> ```

---

## 5. Carga de Datos de Prueba (`seed_data.py`)

El script genera datos representativos con 4 perfiles de riesgo, 3 cursos y credenciales de prueba.

```bash
cd backend
python reset_db.py        # reinicia el esquema (solo en desarrollo)
python -m app.seed_data   # carga estudiantes, cursos, asistencias, notas, predicciones y alertas
```

**Credenciales cargadas:**

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@unsch.edu.pe` | `Admin2026!` |
| Docente | `docente@unsch.edu.pe` | `Docente2026!` |
| Estudiante demo | `estudiante@unsch.edu.pe` | `Est2026!` |
| Estudiantes adicionales | `estudiante2@unsch.edu.pe` … `estudiante11@unsch.edu.pe` | `Est2026!` |

---

## 6. Preparación del Modelo ML

Si los artefactos `model.pkl` y `scaler.pkl` no existen o deben regenerarse:

```bash
cd backend
python -m ml.train
```

Salida esperada:
```
Modelo entrenado (rf-v1.0.0). Accuracy en train: 0.XXX
Artefactos guardados en: backend/ml/artifacts/
```

> Los artefactos pre-entrenados están incluidos en el repositorio en `backend/ml/artifacts/`.

---

## 7. Instalación de Dependencias

**Backend:**
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
npm install
```

### Dependencias frontend añadidas (shadcn/ui y claymorfismo)

Las siguientes dependencias se agregaron respecto a la versión inicial:

| Paquete | Versión | Propósito |
|---|---|---|
| `class-variance-authority` | ^0.7.0 | Variantes de componentes shadcn/ui |
| `clsx` | ^2.1.1 | Composición condicional de clases CSS |
| `tailwind-merge` | ^2.3.0 | Fusión segura de clases Tailwind sin duplicados |
| `@radix-ui/react-slot` | ^1.0.2 | Primitiva `asChild` para componentes |
| `@radix-ui/react-label` | ^2.0.2 | Etiqueta accesible para formularios |
| `@radix-ui/react-tabs` | ^1.0.4 | Tabs accesibles (login/registro) |
| `@radix-ui/react-dialog` | ^1.0.5 | Diálogos modales accesibles |
| `@radix-ui/react-separator` | ^1.0.3 | Separador accesible |
| `@radix-ui/react-avatar` | ^1.0.4 | Avatar de usuario |
| `@radix-ui/react-tooltip` | ^1.0.7 | Tooltips accesibles |
| `tailwindcss-animate` | ^1.0.7 | Animaciones CSS para shadcn/ui |
| `@types/node` | ^20.x | Tipos Node para `path.resolve` en Vite |

---

## 8. Ejecución en Desarrollo

**Backend** (puerto 8000):
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend** (puerto 5173):
```bash
cd frontend
npm run dev
```

Acceder en: `http://localhost:5173`
Documentación API: `http://localhost:8000/docs`

---

## 9. Compilación para Producción

**Frontend:**
```bash
cd frontend
npm run build
```

El resultado queda en `frontend/dist/` — sirve estos archivos con Nginx u otro servidor estático.

**Backend:**
```bash
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

---

## 10. Configuración de Nginx (Ejemplo Producción)

```nginx
# Frontend
server {
    listen 80;
    server_name detecser.unsch.edu.pe;
    root /var/www/detecser/dist;
    index index.html;
    location / { try_files $uri $uri/ /index.html; }
}

# Backend (proxy inverso)
server {
    listen 80;
    server_name api.detecser.unsch.edu.pe;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 11. Lista de Verificación Pre-Despliegue

- [ ] `SECRET_KEY` cambiada a cadena aleatoria de ≥ 32 caracteres
- [ ] `DATABASE_URL` apunta a la BD de producción
- [ ] `CORS_ORIGINS` contiene solo el dominio del frontend en producción
- [ ] `VITE_API_URL` apunta al dominio real del backend
- [ ] Migraciones aplicadas: `alembic upgrade head`
- [ ] Artefactos ML presentes: `backend/ml/artifacts/model.pkl` y `scaler.pkl`
- [ ] Archivo `.env` excluido del repositorio (verificar `.gitignore`)
- [ ] Frontend compilado: `npm run build` sin errores TypeScript
- [ ] Servidor backend iniciado y respondiendo en `GET /`
- [ ] Documentación API accesible en `/docs`
- [ ] Login con `admin@unsch.edu.pe` funciona correctamente
- [ ] Registro de estudiante nuevo funciona y redirige al dashboard
- [ ] Cerrar sesión redirige a `/login` correctamente

---

## 12. Resolución de Problemas Comunes

| Problema | Causa probable | Solución |
|---|---|---|
| `FileNotFoundError: model.pkl` | Artefactos ML ausentes | `python -m ml.train` |
| `asyncpg: connection refused` | PostgreSQL no está corriendo | Iniciar el servicio PostgreSQL |
| `CORS error` en el navegador | `CORS_ORIGINS` incorrecto | Agregar el origen del frontend |
| `HTTP 401` en todas las peticiones | Token expirado o `SECRET_KEY` diferente | Cerrar sesión y volver a iniciar |
| Frontend muestra pantalla en blanco | `VITE_API_URL` incorrecto | Verificar variable y recompilar |
| Va directo al dashboard sin login | Token válido en `localStorage` de sesión anterior | Abrir DevTools → Application → LocalStorage → eliminar `detecser_auth` |
| Botón logout no funciona | Conflicto de estado entre `clearAuth()` y React Router | Verificar que Layout use `window.location.href = '/login'` |
| Columnas `score`/`reason`/`recommendation` no existen | BD anterior sin las columnas nuevas | `python reset_db.py && python -m app.seed_data` |
| Error `tailwindcss-animate` no encontrado | Dependencia no instalada | `npm install tailwindcss-animate` en `frontend/` |
