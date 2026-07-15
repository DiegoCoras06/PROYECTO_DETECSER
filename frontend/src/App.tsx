import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'react-hot-toast'

import Layout from './components/Layout'
import PrivateRoute from './components/PrivateRoute'
import PublicRoute from './components/PublicRoute'

import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import StudentsPage from './pages/StudentsPage'
import StudentDetailPage from './pages/StudentDetailPage'
import CoursesPage from './pages/CoursesPage'
import AttendancePage from './pages/AttendancePage'
import GradesPage from './pages/GradesPage'
import AlertsPage from './pages/AlertsPage'
import ReportsPage from './pages/ReportsPage'
import UsersPage from './pages/UsersPage'

const queryClient = new QueryClient()

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Toaster position="top-right" />
        <Routes>

          {/* ── Rutas públicas ───────────────────────────────────────
              PublicRoute redirige al dashboard si ya hay sesión activa,
              así el login no es accesible cuando ya estás autenticado. */}
          <Route element={<PublicRoute />}>
            <Route path="/login" element={<LoginPage />} />
          </Route>

          {/* ── Rutas privadas ───────────────────────────────────────
              PrivateRoute redirige a /login si no hay token. */}
          <Route element={<PrivateRoute />}>
            <Route element={<Layout />}>

              {/* Accesible para todos los roles autenticados */}
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/students/:id" element={<StudentDetailPage />} />

              {/* Solo admin y docente */}
              <Route element={<PrivateRoute allowedRoles={['admin', 'teacher']} />}>
                <Route path="/students" element={<StudentsPage />} />
                <Route path="/courses" element={<CoursesPage />} />
                <Route path="/courses/:id/attendance" element={<AttendancePage />} />
                <Route path="/courses/:id/grades" element={<GradesPage />} />
                <Route path="/alerts" element={<AlertsPage />} />
                <Route path="/reports" element={<ReportsPage />} />
              </Route>

              {/* Solo admin */}
              <Route element={<PrivateRoute allowedRoles={['admin']} />}>
                <Route path="/users" element={<UsersPage />} />
              </Route>

            </Route>
          </Route>

          {/* ── Rutas raíz y desconocidas ────────────────────────────
              Sin sesión → /login
              Con sesión → /dashboard (lo maneja PrivateRoute arriba) */}
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />

        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
