/**
 * Pruebas unitarias — DashboardPage
 * Cubre: carga, KPIs, distribución de riesgo, alertas recientes, estado vacío.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import DashboardPage from '@/pages/DashboardPage'
import * as dashboardApi from '@/api/dashboard'
import type { DashboardSummary } from '@/types'

// Mock local de navigate para no interferir con MemoryRouter
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => vi.fn() }
})

// Mock de API
vi.mock('@/api/dashboard', () => ({ getDashboardSummary: vi.fn() }))

// ── Helper de render ─────────────────────────────────────────────────────────
function renderDashboard() {
  // QueryClient nuevo en cada test para evitar caché compartida
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 0 } },
  })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

// ── Datos mock ────────────────────────────────────────────────────────────────
const mockSummary: DashboardSummary = {
  total_students: 11,
  total_courses: 3,
  active_alerts: 5,
  risk_distribution: { low: 4, medium: 3, high: 4 },
  recent_alerts: [
    {
      id: 1,
      student_id: 2,
      student_name: 'Rosa Ccaico Flores',
      risk_level: 'high',
      message: 'Riesgo alto detectado.',
      score: 72,
      reason: 'Baja asistencia (55%) y cursos desaprobados',
      recommendation: 'Contactar al estudiante',
      is_managed: false,
      observation: null,
      created_at: '2026-07-09T10:00:00',
    },
    {
      id: 2,
      student_id: 3,
      student_name: 'Luis Huamán Torres',
      risk_level: 'medium',
      message: 'Riesgo medio detectado.',
      score: 45,
      reason: 'Asistencia del 75%',
      recommendation: 'Seguimiento preventivo',
      is_managed: false,
      observation: null,
      created_at: '2026-07-08T09:00:00',
    },
  ],
}

const mockEmpty: DashboardSummary = {
  total_students: 0,
  total_courses: 0,
  active_alerts: 0,
  risk_distribution: { low: 0, medium: 0, high: 0 },
  recent_alerts: [],
}

// ── Tests ────────────────────────────────────────────────────────────────────

describe('DashboardPage — spinner de carga', () => {
  it('muestra el spinner mientras carga', () => {
    vi.mocked(dashboardApi.getDashboardSummary).mockReturnValue(new Promise(() => {}))
    renderDashboard()
    expect(document.querySelector('.animate-spin')).toBeInTheDocument()
  })
})

describe('DashboardPage — KPIs', () => {
  beforeEach(() => {
    vi.mocked(dashboardApi.getDashboardSummary).mockResolvedValue(mockSummary)
  })

  it('muestra el título Panel general', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Panel general')).toBeInTheDocument()
    })
  })

  it('muestra la etiqueta Estudiantes', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Estudiantes')).toBeInTheDocument()
    })
  })

  it('muestra el total de estudiantes como número', async () => {
    renderDashboard()
    await waitFor(() => {
      // '11' aparece dos veces: KPI "Estudiantes" y KPI "Con predicción" (totalWithRisk=11)
      const matches = screen.getAllByText('11')
      expect(matches.length).toBeGreaterThanOrEqual(1)
    })
  })

  it('muestra la etiqueta Cursos activos', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Cursos activos')).toBeInTheDocument()
    })
  })

  it('muestra la etiqueta Alertas activas', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Alertas activas')).toBeInTheDocument()
    })
  })

  it('muestra la etiqueta Con predicción', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Con predicción')).toBeInTheDocument()
    })
  })
})

describe('DashboardPage — distribución de riesgo', () => {
  it('muestra el título Distribución de riesgo', async () => {
    vi.mocked(dashboardApi.getDashboardSummary).mockResolvedValue(mockSummary)
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Distribución de riesgo')).toBeInTheDocument()
    })
  })

  it('muestra mensaje cuando no hay predicciones', async () => {
    vi.mocked(dashboardApi.getDashboardSummary).mockResolvedValue(mockEmpty)
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText(/sin datos de predicción/i)).toBeInTheDocument()
    })
  })
})

describe('DashboardPage — alertas recientes', () => {
  beforeEach(() => {
    vi.mocked(dashboardApi.getDashboardSummary).mockResolvedValue(mockSummary)
  })

  it('muestra el título Alertas recientes', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Alertas recientes')).toBeInTheDocument()
    })
  })

  it('muestra el nombre del estudiante en la alerta', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('Rosa Ccaico Flores')).toBeInTheDocument()
    })
  })

  it('muestra la razón de la alerta', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText(/Baja asistencia \(55%\)/i)).toBeInTheDocument()
    })
  })

  it('muestra la recomendación de la alerta', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText(/Contactar al estudiante/i)).toBeInTheDocument()
    })
  })

  it('muestra el score numérico de la alerta', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('72')).toBeInTheDocument()
    })
  })

  it('muestra el botón Ver todas las alertas', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /ver todas las alertas/i })).toBeInTheDocument()
    })
  })
})

describe('DashboardPage — estado vacío', () => {
  it('muestra mensaje cuando no hay alertas recientes', async () => {
    vi.mocked(dashboardApi.getDashboardSummary).mockResolvedValue(mockEmpty)
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText(/no hay alertas recientes/i)).toBeInTheDocument()
    })
  })
})
