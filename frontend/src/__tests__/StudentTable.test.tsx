/**
 * Pruebas unitarias — StudentsPage (tabla de estudiantes)
 *
 * StudentsPage usa los componentes reales: Table, Badge, Spinner, Input de
 * src/components/. Los tests se basan en el DOM real que renderizan,
 * sin mockear esos componentes.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import StudentsPage from '@/pages/StudentsPage'
import * as studentsApi from '@/api/students'
import type { Student } from '@/types'

// Mock local de navigate
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => vi.fn() }
})

vi.mock('@/api/students', () => ({ listStudents: vi.fn() }))

// ── Datos de prueba ──────────────────────────────────────────────────────────
const students: Student[] = [
  {
    id: 1, user_id: 10, code: 'EST00001', school_name: 'Ing. Sistemas',
    admission_year: 2022, current_cycle: 5,
    full_name: 'Ana Quispe Mamani', email: 'ana@unsch.edu.pe',
    latest_risk_level: 'low',
  },
  {
    id: 2, user_id: 11, code: 'EST00002', school_name: 'Contabilidad',
    admission_year: 2023, current_cycle: 3,
    full_name: 'Jhonatan Palomino Cárdenas', email: 'jhon@unsch.edu.pe',
    latest_risk_level: 'high',
  },
  {
    id: 3, user_id: 12, code: 'EST00003', school_name: 'Ing. Sistemas',
    admission_year: 2021, current_cycle: 7,
    full_name: 'Rosa Ccaico Flores', email: 'rosa@unsch.edu.pe',
    latest_risk_level: null,
  },
]

// ── Helper de render ─────────────────────────────────────────────────────────
function renderStudents() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 0 } },
  })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <StudentsPage />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

// ── Tests ────────────────────────────────────────────────────────────────────

describe('StudentsPage — render', () => {
  it('muestra el spinner mientras carga', () => {
    vi.mocked(studentsApi.listStudents).mockReturnValue(new Promise(() => {}))
    renderStudents()
    // Spinner real usa SVG animado con clase animate-spin
    expect(document.querySelector('.animate-spin')).toBeInTheDocument()
  })

  it('muestra el título Estudiantes', async () => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue(students)
    renderStudents()
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /estudiantes/i })).toBeInTheDocument()
    })
  })

  it('muestra todos los estudiantes cargados', async () => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue(students)
    renderStudents()
    await waitFor(() => {
      expect(screen.getByText('Ana Quispe Mamani')).toBeInTheDocument()
      expect(screen.getByText('Jhonatan Palomino Cárdenas')).toBeInTheDocument()
      expect(screen.getByText('Rosa Ccaico Flores')).toBeInTheDocument()
    })
  })

  it('muestra los códigos de estudiante', async () => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue(students)
    renderStudents()
    await waitFor(() => {
      expect(screen.getByText('EST00001')).toBeInTheDocument()
      expect(screen.getByText('EST00002')).toBeInTheDocument()
    })
  })

  it('muestra la lista vacía cuando no hay estudiantes', async () => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue([])
    renderStudents()
    // Con lista vacía no hay filas pero sí el encabezado
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /estudiantes/i })).toBeInTheDocument()
    })
    expect(screen.queryByText('Ana Quispe Mamani')).not.toBeInTheDocument()
  })
})

describe('StudentsPage — niveles de riesgo', () => {
  beforeEach(() => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue(students)
  })

  it('muestra badge bajo para Ana Quispe', async () => {
    renderStudents()
    // Badge real renderiza el texto del nivel: 'Bajo', 'Medio', 'Alto'
    await waitFor(() => {
      expect(screen.getByText('Bajo')).toBeInTheDocument()
    })
  })

  it('muestra badge alto para Jhonatan Palomino', async () => {
    renderStudents()
    await waitFor(() => {
      expect(screen.getByText('Alto')).toBeInTheDocument()
    })
  })

  it('muestra Sin calcular para estudiante sin predicción', async () => {
    renderStudents()
    await waitFor(() => {
      expect(screen.getByText('Sin calcular')).toBeInTheDocument()
    })
  })
})

describe('StudentsPage — campo de búsqueda', () => {
  beforeEach(() => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue(students)
  })

  it('muestra el campo de búsqueda', async () => {
    renderStudents()
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/buscar por nombre o código/i)).toBeInTheDocument()
    })
  })

  it('filtra por nombre al escribir', async () => {
    renderStudents()
    const user = userEvent.setup()
    await waitFor(() => screen.getByText('Ana Quispe Mamani'))

    await user.type(screen.getByPlaceholderText(/buscar por nombre o código/i), 'Rosa')

    await waitFor(() => {
      expect(screen.getByText('Rosa Ccaico Flores')).toBeInTheDocument()
      expect(screen.queryByText('Ana Quispe Mamani')).not.toBeInTheDocument()
    })
  })

  it('filtra por código al escribir', async () => {
    renderStudents()
    const user = userEvent.setup()
    await waitFor(() => screen.getByText('Ana Quispe Mamani'))

    await user.type(screen.getByPlaceholderText(/buscar por nombre o código/i), 'EST00002')

    await waitFor(() => {
      expect(screen.getByText('Jhonatan Palomino Cárdenas')).toBeInTheDocument()
      expect(screen.queryByText('Ana Quispe Mamani')).not.toBeInTheDocument()
    })
  })

  it('vuelve a mostrar todos al borrar la búsqueda', async () => {
    renderStudents()
    const user = userEvent.setup()
    await waitFor(() => screen.getByText('Ana Quispe Mamani'))

    const input = screen.getByPlaceholderText(/buscar por nombre o código/i)
    await user.type(input, 'Rosa')
    await user.clear(input)

    await waitFor(() => {
      expect(screen.getByText('Ana Quispe Mamani')).toBeInTheDocument()
      expect(screen.getByText('Rosa Ccaico Flores')).toBeInTheDocument()
    })
  })

  it('no muestra resultados cuando la búsqueda no coincide', async () => {
    renderStudents()
    const user = userEvent.setup()
    await waitFor(() => screen.getByText('Ana Quispe Mamani'))

    await user.type(
      screen.getByPlaceholderText(/buscar por nombre o código/i),
      'XYZ_INEXISTENTE'
    )

    await waitFor(() => {
      expect(screen.queryByText('Ana Quispe Mamani')).not.toBeInTheDocument()
      expect(screen.queryByText('Rosa Ccaico Flores')).not.toBeInTheDocument()
    })
  })
})

describe('StudentsPage — navegación', () => {
  it('muestra un botón Ver detalle por cada estudiante', async () => {
    vi.mocked(studentsApi.listStudents).mockResolvedValue(students)
    renderStudents()
    await waitFor(() => {
      const botones = screen.getAllByRole('button', { name: /ver detalle/i })
      expect(botones).toHaveLength(students.length)
    })
  })
})
