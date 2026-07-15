# DETECSER — MVP
Plataforma de detección temprana de riesgo de deserción — UNSCH

Código generado a partir de `design.md`, `spec.md` y `tasks.md`. Cubre:
- **Backend** (FastAPI + PostgreSQL + SQLAlchemy async): auth con bloqueo por intentos,
  CRUD de usuarios/cursos/estudiantes, asistencia y notas con promedio automático,
  motor de riesgo con Random Forest, alertas automáticas, dashboard y reportes PDF/Excel.
- **ML**: `ml/train.py` entrena con datos sintéticos (seed=42), `ml/predictor.py` y
  `ml/feature_engineering.py` implementan el pipeline descrito en el diseño.
- **Frontend** (React + TypeScript + Tailwind): todas las páginas de `design.md` §5,
  componentes reutilizables, Zustand para auth, React Query para datos.

Ya validado: el backend importa y arranca sin errores, el login/bloqueo/riesgo/dashboard/reportes
se probaron end-to-end contra SQLite, y el frontend compila (`tsc -b`) y construye (`vite build`)
sin errores.

## Puesta en marcha

```bash
# 1. Base de datos
createdb detecser_db

# 2. Backend
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                # ajusta DATABASE_URL y SECRET_KEY
alembic revision --autogenerate -m "initial"
alembic upgrade head
python -m app.seed_data             # crea admin/docente/estudiante + datos de prueba
python -m ml.train                  # entrena el modelo (ya viene un artefacto pre-entrenado)
uvicorn app.main:app --reload       # http://localhost:8000/docs

# 3. Frontend
cd ../frontend
npm install
npm run dev                         # http://localhost:5173
```

**Credenciales de prueba:**
| Email | Contraseña | Rol |
|-------|-----------|-----|
| admin@unsch.edu.pe | Admin2026! | admin |
| docente@unsch.edu.pe | Docente2026! | teacher |
| estudiante@unsch.edu.pe | Est2026! | student |

## Lo que falta para producción (Semana 4 de `tasks.md`)
- Tests automatizados (`tests/` con pytest, fixtures SQLite en memoria)
- Reentrenar el modelo ML con datos reales (el synthetic actual es solo un punto de partida razonable)
- Revisar CORS/`.env` de producción y agregar HTTPS
- Componentes UI (`Modal`, `Table`, etc.) están listos pero puedes ajustarlos a tu identidad visual

## Notas de arquitectura
- El recálculo de riesgo se dispara automáticamente en `BackgroundTasks` tras guardar
  asistencia o notas (`app/risk_engine.py::recalculate_risk_background`), igual que pide RF-06.
- `Grade.compute_average()` centraliza la fórmula `p1×30% + p2×30% + final×40%` y el corte de aprobación (≥11).
- El acceso por rol se controla con `app/deps.py::require(*roles)` en backend y
  `PrivateRoute` + rutas anidadas en frontend (ver `App.tsx`).
