import { Navigate, Outlet } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'

/**
 * Protege rutas públicas (login, registro).
 * - Con sesión activa → redirige a /dashboard (ya estás logueado)
 * - Sin sesión → muestra la página pública normalmente
 */
export default function PublicRoute() {
  const token = useAuthStore((s) => s.token)
  return token ? <Navigate to="/dashboard" replace /> : <Outlet />
}
