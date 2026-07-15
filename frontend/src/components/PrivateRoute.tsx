import { Navigate, Outlet } from 'react-router-dom'
import type { UserRole } from '../types'
import { useAuthStore } from '../store/authStore'

interface PrivateRouteProps {
  allowedRoles?: UserRole[]
}

/**
 * Protege rutas autenticadas.
 * - Sin token → redirige a /login
 * - Con token pero rol insuficiente → redirige a /dashboard
 */
export default function PrivateRoute({ allowedRoles }: PrivateRouteProps) {
  const { token, role } = useAuthStore()

  if (!token) return <Navigate to="/login" replace />

  if (allowedRoles && role && !allowedRoles.includes(role)) {
    return <Navigate to="/dashboard" replace />
  }

  return <Outlet />
}
