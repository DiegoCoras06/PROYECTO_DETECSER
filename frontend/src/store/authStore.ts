import { create } from 'zustand'
import type { UserRole } from '../types'

interface AuthState {
  token: string | null
  role: UserRole | null
  fullName: string | null
  setAuth: (token: string, role: UserRole, fullName: string) => void
  clearAuth: () => void
}

const STORAGE_KEY = 'detecser_auth'

/**
 * Decodifica la parte payload del JWT (sin verificar firma).
 * Solo se usa en el cliente para comprobar si el token ya expiró.
 */
function decodeJwtPayload(token: string): { exp?: number } | null {
  try {
    const parts = token.split('.')
    if (parts.length !== 3) return null
    // Base64url → Base64 estándar
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const json = atob(base64)
    return JSON.parse(json)
  } catch {
    return null
  }
}

/**
 * Devuelve true si el token JWT ya expiró o no es válido.
 */
function isTokenExpired(token: string): boolean {
  const payload = decodeJwtPayload(token)
  if (!payload || typeof payload.exp !== 'number') return true
  // exp está en segundos UNIX; Date.now() en milisegundos
  return payload.exp * 1000 < Date.now()
}

function loadInitial(): { token: string | null; role: UserRole | null; fullName: string | null } {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return { token: null, role: null, fullName: null }

    const parsed = JSON.parse(raw) as { token?: string; role?: UserRole; fullName?: string }

    // Si el token expiró, limpiamos localStorage y retornamos vacío
    if (!parsed.token || isTokenExpired(parsed.token)) {
      localStorage.removeItem(STORAGE_KEY)
      return { token: null, role: null, fullName: null }
    }

    return {
      token: parsed.token ?? null,
      role: parsed.role ?? null,
      fullName: parsed.fullName ?? null,
    }
  } catch {
    localStorage.removeItem(STORAGE_KEY)
    return { token: null, role: null, fullName: null }
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  ...loadInitial(),

  setAuth: (token, role, fullName) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ token, role, fullName }))
    set({ token, role, fullName })
  },

  clearAuth: () => {
    localStorage.removeItem(STORAGE_KEY)
    set({ token: null, role: null, fullName: null })
  },
}))
