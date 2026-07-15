# 07 — Diseño de Interfaz de Usuario

**Sistema:** DETECSER
**Versión:** 1.1.0
**Tecnología:** React 18 + TypeScript + TailwindCSS + **shadcn/ui** + Vite
**Estilo visual:** Claymorfismo

---

## 1. Sistema de Diseño — Claymorfismo

La interfaz usa **claymorfismo** de forma consistente en todos los componentes. Las características visuales son:

| Elemento | Descripción |
|---|---|
| Sombras | Coloreadas y gruesas (`6px 6px 0px rgba(color, 0.20)`), no negras |
| Fondos | Colores pastel suaves: `clay-purple`, `clay-blue`, `clay-green`, `clay-amber`, `clay-red` |
| Bordes | `2px solid rgba(255,255,255,0.80)` — borde blanco translúcido que da sensación de volumen |
| Radios | Generosos: `rounded-2xl` (16px) y `rounded-3xl` (24px) como base |
| Fondo global | Gradiente radial suave con manchas pastel violeta/azul/púrpura fijo al viewport |
| Botones | Borde `2px`, sombra clay de color del botón, efecto `active:translate-y-0.5` al pulsar |
| Inputs | Fondo `clay-purple/60`, sombra interna (inset), radio `xl` |
| Hover | `hover:-translate-y-1` con sombra más grande — efecto de elevación suave |

### Librería de componentes: shadcn/ui

Todos los componentes base están en `frontend/src/components/ui/`:

| Componente | Personalización clay |
|---|---|
| `Card` | `rounded-2xl`, `border-2 border-white/80`, `shadow-clay` |
| `Button` | Variantes: `brand`, `default`, `outline`, `ghost`, `destructive`, `secondary` |
| `Input` | Fondo pastel, sombra interna, `rounded-xl`, foco con ring de color |
| `Tabs / TabsList / TabsTrigger` | Contenedor inset clay; tab activo elevado con sombra |
| `Badge` | `border-2`, sombra clay coloreada por nivel de riesgo |
| `Separator` | Línea sutil `bg-border` |
| `Label` | Texto `xs` uppercase tracking-wide para campos de formulario |

### Utilidad `cn()` — `src/lib/utils.ts`
Combina `clsx` + `tailwind-merge` para composición segura de clases Tailwind.

---

## 2. Estructura General de la Interfaz

```
┌──────────────────────────────────────────────────────────────┐
│  Sidebar clay (izquierda, fija, 256px)  │  Área de contenido │
│                                         │                    │
│  [Logo DETECSER + ícono escuela]        │  Topbar clay       │
│  UNSCH · 2026                           │  (fecha del día)   │
│  ─────────────────────────────          │  ────────────────  │
│  • Panel           (todos)              │                    │
│  • Estudiantes     (admin, docente)     │  <Página actual>   │
│  • Cursos          (admin, docente)     │                    │
│  • Alertas         (admin, docente)     │                    │
│  • Reportes        (admin, docente)     │                    │
│  • Usuarios        (solo admin)         │                    │
│  ─────────────────────────────          │                    │
│  [Avatar inicial] Nombre                │                    │
│  Rol (label pequeño)  [ícono logout]    │                    │
└──────────────────────────────────────────────────────────────┘
```

**Sidebar:** degradado `brand-900 → #1a1640`, orbs blur decorativos, nav links con borde `2px border-transparent` que se activa en azul al seleccionar.

**Cerrar sesión:** usa `window.location.href = '/login'` para garantizar recarga completa del estado y evitar condiciones de carrera con el router.

---

## 3. Árbol de Rutas (código real)

| Ruta real | Componente | Roles | Guarda |
|---|---|---|---|
| `/login` | `LoginPage` | Público | `PublicRoute` (redirige a `/dashboard` si hay sesión) |
| `/dashboard` | `DashboardPage` | Todos | `PrivateRoute` |
| `/students` | `StudentsPage` | admin, teacher | `PrivateRoute(admin,teacher)` |
| `/students/:id` | `StudentDetailPage` | Todos | `PrivateRoute` |
| `/courses` | `CoursesPage` | admin, teacher | `PrivateRoute(admin,teacher)` |
| `/courses/:id/attendance` | `AttendancePage` | admin, teacher | `PrivateRoute(admin,teacher)` |
| `/courses/:id/grades` | `GradesPage` | admin, teacher | `PrivateRoute(admin,teacher)` |
| `/alerts` | `AlertsPage` | admin, teacher | `PrivateRoute(admin,teacher)` |
| `/reports` | `ReportsPage` | admin, teacher | `PrivateRoute(admin,teacher)` |
| `/users` | `UsersPage` | admin | `PrivateRoute(admin)` |
| `/` | — | — | Redirige a `/login` |
| `/*` | — | — | Redirige a `/login` |

### Guardas de Ruta

**`PrivateRoute`** — sin token → `/login`; con token pero rol insuficiente → `/dashboard`.

**`PublicRoute`** *(nuevo)* — si ya hay token válido → `/dashboard`; sin token → muestra la página pública. Impide que un usuario autenticado vea el login.

---

## 4. Gestión de Sesión — `authStore.ts`

Almacén Zustand con persistencia en `localStorage` bajo la clave `detecser_auth`.

**Validación de expiración al arrancar:**
- Al iniciar la app, `loadInitial()` decodifica el payload del JWT (sin verificar firma).
- Compara `payload.exp * 1000` con `Date.now()`.
- Si el token expiró → borra `localStorage` y arranca sin sesión → usuario ve el login.
- Si sigue vigente → restaura `{ token, role, fullName }` → usuario va al dashboard.

```
authStore = {
  token: string | null,
  role: "admin" | "teacher" | "student" | null,
  fullName: string | null,
  setAuth(token, role, fullName) → guarda en localStorage,
  clearAuth()                   → elimina de localStorage
}
```

---

## 5. Descripción de Páginas

### 5.1 PáginaInicioSesion (`/login`)

Fondo: degradado profundo `brand-900 → brand-500` con orbs blur decorativos y esferas flotantes.

**Estructura:**
- Logo institucional en caja glassmorphism clay (`bg-white/15`, `border-2 border-white/30`)
- Card clay central (`shadow-clay-xl`, `border-2 border-white/80`)
- **Tabs clay con dos pestañas:**
  - **"Iniciar sesión"** — campos correo y contraseña con ojo de visibilidad, validación Zod.
  - **"Registrarse"** — formulario completo para estudiantes nuevos con aviso ámbar clay.

**Formulario de registro (pestaña "Registrarse"):**
- Campos: nombre completo, correo, contraseña ×2, escuela profesional, año de ingreso, ciclo actual, DNI (opcional), teléfono (opcional).
- Aviso clay ámbar: *"Solo para estudiantes. Docentes y administradores soliciten su cuenta al área correspondiente."*
- Validación con React Hook Form + Zod en el cliente antes de enviar.
- Al registrarse: token guardado → redirige a `/dashboard`.

---

### 5.2 PáginaPanel (`/dashboard`)

**Sección 1 — 4 tarjetas KPI clay** (colores pastel por tema):
- Total estudiantes → `clay-purple`
- Cursos activos → `clay-blue`
- Alertas activas → `clay-amber` (con ícono de alerta si > 0)
- Con predicción → `clay-red` (con ícono si hay nivel alto)

**Sección 2 — Gráfico de torta** (card `clay-purple/60`):
- Recharts `PieChart` con `innerRadius=52`, stroke blanco entre sectores.
- Mini-tarjetas clay bajo el gráfico: count por nivel (bajo/medio/alto).

**Sección 3 — Alertas recientes** (card blanca):
- Hasta 5 alertas con fondo pastel por nivel, score en barra de progreso, razón y recomendación.
- Botón "Gestionar" clay que navega a `/alerts`.

---

### 5.3 PáginaAlertas (`/alerts`)

**Resumen rápido:** 3 tarjetas clicables (alto/medio/bajo) que actúan como filtros de nivel.

**Filtros pill clay:** estado (todas/pendientes/gestionadas) + nivel (todos/alto/medio/bajo).

**Tarjetas de alerta individuales:**
- Fondo pastel por nivel con borde izquierdo de color.
- `ScoreGauge`: número grande + etiqueta "score" + barra de progreso, todo en caja clay coloreada.
- Sección de razón con ícono triángulo de advertencia.
- Caja de recomendación con fondo blanco semitransparente y sombra inset.
- Fecha + botón "Gestionar alerta" clay.

**Modal de gestión:**
- Header clay coloreado con ícono de nivel.
- Resumen de motivo y acción sugerida.
- Textarea con fondo `clay-purple/50` y sombra inset.
- Botones "Cancelar" (outline) y "Marcar gestionada" (brand).
- Fondo del modal: `bg-black/30 backdrop-blur-sm`.

---

### 5.4 Otras páginas (sin cambios de estructura)

| Página | Ruta | Notas |
|---|---|---|
| PáginaEstudiantes | `/students` | Lista con badges clay de nivel de riesgo |
| PáginaDetalleEstudiante | `/students/:id` | Pestañas: asistencias, calificaciones, predicciones |
| PáginaCursos | `/courses` | Lista + modal de creación y matrícula |
| PáginaAsistencias | `/courses/:id/attendance` | Registro masivo por fecha |
| PáginaCalificaciones | `/courses/:id/grades` | Edición inline de notas |
| PáginaReportes | `/reports` | Botones PDF y Excel |
| PáginaUsuarios | `/users` | Solo admin — gestión de cuentas |

---

## 6. Componentes del Sistema

| Componente | Ubicación | Descripción |
|---|---|---|
| `Layout` | `components/Layout.tsx` | Sidebar clay + topbar; logout con `window.location.href` |
| `PrivateRoute` | `components/PrivateRoute.tsx` | Sin token → `/login`; rol insuficiente → `/dashboard` |
| `PublicRoute` | `components/PublicRoute.tsx` | Con token → `/dashboard`; sin token → muestra hijo |
| `Button` | `components/ui/button.tsx` | 6 variantes clay con sombras coloreadas |
| `Card / CardHeader / CardContent...` | `components/ui/card.tsx` | Base clay: `rounded-2xl`, `shadow-clay` |
| `Input` | `components/ui/input.tsx` | Fondo pastel, sombra inset, `rounded-xl` |
| `Tabs / TabsList / TabsTrigger` | `components/ui/tabs.tsx` | Contenedor inset; activo elevado |
| `Badge` | `components/ui/badge.tsx` | Variantes: low, medium, high con sombras clay |
| `Label` | `components/ui/label.tsx` | Etiqueta accesible para formularios |
| `Separator` | `components/ui/separator.tsx` | Divisor sutil |
| `cn()` | `lib/utils.ts` | `clsx + tailwind-merge` |

---

## 7. Gestión de Estado (React Query)

| Consulta | Query key | Invalidación |
|---|---|---|
| Resumen del panel | `['dashboard-summary']` | Manual tras gestionar alerta |
| Lista de alertas | `['alerts']` | Manual tras gestionar |
| Lista de estudiantes | `['students']` | En foco de ventana |
| Detalle de estudiante | `['student', id]` | Manual tras mutación |
| Lista de cursos | `['courses']` | En foco de ventana |
| Asistencias | `['attendance', cursoId, fecha]` | Manual tras guardar |
| Calificaciones | `['grades', cursoId]` | Manual tras guardar |
| Predicciones | `['predictions', studentId]` | Manual tras calcular |

---

## 8. Paleta de Colores Clay

| Token Tailwind | Valor hex aprox. | Uso principal |
|---|---|---|
| `clay-purple` | `#e8e5fa` | Fondo de inputs, tarjeta KPI estudiantes, tab list |
| `clay-blue` | `#e2eefa` | Tarjeta KPI cursos |
| `clay-green` | `#e2f5ed` | Alertas nivel bajo, éxito |
| `clay-amber` | `#fdf3e2` | Alertas nivel medio, avisos |
| `clay-red` | `#fce8e8` | Alertas nivel alto, peligro |
| `brand-900` | `#312e81` | Sidebar (base) |
| `brand-600` | `#4f46e5` | Botón brand, nav activo |
| Sombra clay base | `6px 6px 0px rgba(99,91,199,0.20)` | Cards, botones |
| Sombra clay brand | `6px 6px 0px rgba(67,56,202,0.35)` | Botón brand |
| Sombra clay red | `6px 6px 0px rgba(220,38,38,0.22)` | Alertas alto |
| Sombra clay amber | `6px 6px 0px rgba(217,119,6,0.22)` | Alertas medio |
| Sombra clay green | `6px 6px 0px rgba(16,185,129,0.22)` | Alertas bajo |
