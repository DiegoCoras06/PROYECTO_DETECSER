import { NavLink, Outlet } from 'react-router-dom'
import {
  LayoutDashboard, GraduationCap, BookOpen, Bell,
  FileBarChart, UserCog, LogOut, School,
} from 'lucide-react'
import { useAuthStore } from '@/store/authStore'
import { cn } from '@/lib/utils'
import type { UserRole } from '@/types'

interface NavItem {
  to: string; label: string; icon: typeof LayoutDashboard; roles: UserRole[]
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Panel',       icon: LayoutDashboard, roles: ['admin','teacher','student'] },
  { to: '/students',  label: 'Estudiantes', icon: GraduationCap,   roles: ['admin','teacher'] },
  { to: '/courses',   label: 'Cursos',      icon: BookOpen,        roles: ['admin','teacher'] },
  { to: '/alerts',    label: 'Alertas',     icon: Bell,            roles: ['admin','teacher'] },
  { to: '/reports',   label: 'Reportes',    icon: FileBarChart,    roles: ['admin','teacher'] },
  { to: '/users',     label: 'Usuarios',    icon: UserCog,         roles: ['admin'] },
]

const ROLE_LABEL: Record<UserRole, string> = {
  admin: 'Administrador', teacher: 'Docente', student: 'Estudiante',
}

export default function Layout() {
  const { role, fullName, clearAuth } = useAuthStore()
  const visibleItems = NAV_ITEMS.filter(item => role && item.roles.includes(role))

  const handleLogout = () => {
    clearAuth()                        // limpia token del store + localStorage
    window.location.href = '/login'    // recarga completa → PublicRoute ve token=null → muestra login
  }

  return (
    <div className="flex min-h-screen">

      {/* ── Sidebar clay ───────────────────────────────────────── */}
      <aside
        className={cn(
          'relative flex w-64 flex-col justify-between',
          // Clay lateral: fondo degradado indigo profundo con ligera transparencia
          'bg-gradient-to-b from-brand-900 via-brand-900 to-[#1a1640]',
          'border-r-4 border-brand-700/40',
          // Sombra lateral clay
          'shadow-[8px_0px_24px_rgba(67,56,202,0.25)]',
        )}
      >
        {/* Orbs decorativos */}
        <div className="pointer-events-none absolute top-12 -right-8 h-32 w-32 rounded-full bg-brand-600/20 blur-2xl" />
        <div className="pointer-events-none absolute bottom-24 -left-6 h-24 w-24 rounded-full bg-violet-500/15 blur-2xl" />

        <div className="relative z-10">
          {/* Logo */}
          <div className="flex items-center gap-3 px-5 py-6">
            <div className={cn(
              'flex h-11 w-11 items-center justify-center rounded-2xl',
              'bg-white/10 border-2 border-white/20',
              'shadow-[4px_4px_0px_rgba(255,255,255,0.08)]',
            )}>
              <School size={22} className="text-brand-200" />
            </div>
            <div className="leading-tight">
              <p className="font-display text-base font-bold tracking-tight text-white">DETECSER</p>
              <p className="text-[10px] font-medium text-brand-300/80 uppercase tracking-widest">UNSCH · 2026</p>
            </div>
          </div>

          <div className="mx-4 mb-3 h-px bg-gradient-to-r from-transparent via-brand-500/40 to-transparent" />

          {/* Navegación */}
          <nav className="flex flex-col gap-1 px-3">
            {visibleItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) => cn(
                  'flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold',
                  'transition-all duration-150',
                  isActive
                    ? [
                        'bg-white/15 text-white',
                        'border-2 border-white/20',
                        'shadow-[4px_4px_0px_rgba(255,255,255,0.06)]',
                      ].join(' ')
                    : 'text-brand-200/80 hover:bg-white/8 hover:text-white border-2 border-transparent',
                )}
              >
                <Icon size={17} />
                {label}
              </NavLink>
            ))}
          </nav>
        </div>

        {/* Perfil */}
        <div className="relative z-10 px-4 pb-5">
          <div className="mx-0 mb-3 h-px bg-gradient-to-r from-transparent via-brand-500/40 to-transparent" />
          <div className={cn(
            'flex items-center gap-3 rounded-2xl p-3',
            'bg-white/8 border-2 border-white/10',
          )}>
            {/* Avatar clay */}
            <div className={cn(
              'flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl',
              'bg-gradient-to-br from-brand-400 to-brand-600',
              'border-2 border-white/20 text-sm font-bold text-white',
              'shadow-[3px_3px_0px_rgba(67,56,202,0.30)]',
            )}>
              {fullName?.charAt(0).toUpperCase() ?? '?'}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-white">{fullName}</p>
              {role && (
                <span className="text-[10px] font-medium text-brand-300/80 uppercase tracking-wide">
                  {ROLE_LABEL[role]}
                </span>
              )}
            </div>
            <button
              onClick={handleLogout}
              className="flex-shrink-0 rounded-lg p-1.5 text-brand-300/70 transition-colors hover:bg-white/10 hover:text-white"
              title="Cerrar sesión"
            >
              <LogOut size={15} />
            </button>
          </div>
        </div>
      </aside>

      {/* ── Área de contenido ──────────────────────────────────── */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Topbar clay */}
        <header className={cn(
          'flex h-14 items-center justify-between px-8',
          'bg-white/60 backdrop-blur-sm',
          'border-b-2 border-white/80',
          'shadow-[0_4px_12px_rgba(99,91,199,0.08)]',
        )}>
          <p className="text-sm font-medium text-muted-foreground">
            Sistema de Detección Temprana de Riesgo de Deserción
          </p>
          <p className="text-xs text-muted-foreground">
            {new Date().toLocaleDateString('es-PE', {
              weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
            })}
          </p>
        </header>

        <main className="flex-1 overflow-y-auto px-8 py-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
