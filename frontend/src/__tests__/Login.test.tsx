/**
 * Pruebas unitarias — LoginPage
 * Cubre: render, validación Zod, submit login, submit registro,
 *        manejo de errores de API, navegación tras éxito.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import LoginPage from '@/pages/LoginPage'
import * as authApi from '@/api/auth'

// ── Mock de navigate LOCAL (no global, para no interferir con MemoryRouter) ───
const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => mockNavigate }
})

// ── Mock de API de auth ───────────────────────────────────────────────────────
vi.mock('@/api/auth', () => ({
  login: vi.fn(),
  register: vi.fn(),
}))

// ── Helper de render ─────────────────────────────────────────────────────────
function renderLogin() {
  mockNavigate.mockClear()
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

// ── Tests ────────────────────────────────────────────────────────────────────

describe('LoginPage — renderizado', () => {
  it('muestra el título DETECSER', () => {
    renderLogin()
    // Usa getAllByText porque DETECSER puede aparecer en más de un elemento
    const titles = screen.getAllByText('DETECSER')
    expect(titles.length).toBeGreaterThan(0)
  })

  it('muestra el texto de la universidad', () => {
    renderLogin()
    expect(screen.getByText(/Huamanga/i)).toBeInTheDocument()
  })

  it('muestra las dos pestañas: Iniciar sesión y Registrarse', () => {
    renderLogin()
    // Las tabs de Radix usan role="tab"
    expect(screen.getByRole('tab', { name: /iniciar sesión/i })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: /registrarse/i })).toBeInTheDocument()
  })

  it('muestra los campos de login por defecto', () => {
    renderLogin()
    expect(screen.getByPlaceholderText('usuario@unsch.edu.pe')).toBeInTheDocument()
    // Solo el primero de los campos contraseña (el de login, visible por defecto)
    expect(screen.getAllByPlaceholderText('••••••••').length).toBeGreaterThan(0)
  })

  it('muestra el botón iniciar sesión', () => {
    renderLogin()
    expect(screen.getByRole('button', { name: /iniciar sesión/i })).toBeInTheDocument()
  })
})

describe('LoginPage — validación del formulario de login', () => {
  it('muestra error si el correo es inválido', async () => {
    renderLogin()
    const user = userEvent.setup()
    // Necesitamos que react-hook-form procese un email inválido. En jsdom,
    // userEvent.type en un input[type=email] puede ser filtrado antes de llegar al store.
    // Usamos fireEvent para forzar el valor y luego disparamos el submit del formulario.
    const emailInput = screen.getByPlaceholderText('usuario@unsch.edu.pe')
    const pwInputs = screen.getAllByPlaceholderText('••••••••')
    const { fireEvent } = await import('@testing-library/react')
    // Establecer valor del campo email directamente en el DOM
    fireEvent.change(emailInput, { target: { value: 'noescorreo' } })
    // Escribir contraseña válida (≥6 chars) para que Zod llegue a validar el email
    fireEvent.change(pwInputs[0], { target: { value: 'pass123' } })
    // Encontrar el formulario y enviarlo
    const form = emailInput.closest('form')!
    fireEvent.submit(form)
    await waitFor(() => {
      // El error de Zod se muestra en un <p> con clase text-red-600
      // Buscamos por texto contenido ignorando case
      expect(
        screen.getByText(/correo electrónico inválido/i)
      ).toBeInTheDocument()
    }, { timeout: 5000 })
  })

  it('muestra error si la contraseña es muy corta', async () => {
    renderLogin()
    const user = userEvent.setup()
    await user.type(screen.getByPlaceholderText('usuario@unsch.edu.pe'), 'ok@test.com')
    const passwordInputs = screen.getAllByPlaceholderText('••••••••')
    await user.type(passwordInputs[0], '12345')
    await user.click(screen.getByRole('button', { name: /iniciar sesión/i }))
    await waitFor(() => {
      expect(screen.getByText(/mínimo 6 caracteres/i)).toBeInTheDocument()
    }, { timeout: 5000 })
  })
})

describe('LoginPage — submit login', () => {
  beforeEach(() => { mockNavigate.mockClear() })

  it('llama a la API y navega al dashboard en login exitoso', async () => {
    vi.mocked(authApi.login).mockResolvedValueOnce({
      access_token: 'tok123',
      role: 'admin',
      full_name: 'Admin Test',
    })
    renderLogin()
    const user = userEvent.setup()
    await user.type(screen.getByPlaceholderText('usuario@unsch.edu.pe'), 'admin@unsch.edu.pe')
    const pwInputs = screen.getAllByPlaceholderText('••••••••')
    await user.type(pwInputs[0], 'Admin2026!')
    await user.click(screen.getByRole('button', { name: /iniciar sesión/i }))

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith('admin@unsch.edu.pe', 'Admin2026!')
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard')
    })
  })

  it('muestra error cuando la API falla', async () => {
    vi.mocked(authApi.login).mockRejectedValueOnce({
      response: { data: { detail: 'Correo o contraseña incorrectos' } },
    })
    const toastMod = await import('react-hot-toast')
    const toastError = vi.spyOn(toastMod.default, 'error')

    renderLogin()
    const user = userEvent.setup()
    await user.type(screen.getByPlaceholderText('usuario@unsch.edu.pe'), 'x@x.com')
    const pwInputs = screen.getAllByPlaceholderText('••••••••')
    await user.type(pwInputs[0], 'password')
    await user.click(screen.getByRole('button', { name: /iniciar sesión/i }))

    await waitFor(() => {
      expect(toastError).toHaveBeenCalledWith('Correo o contraseña incorrectos')
    })
  })
})

describe('LoginPage — pestaña Registrarse', () => {
  it('muestra el aviso de solo estudiantes al cambiar a Registrarse', async () => {
    renderLogin()
    const user = userEvent.setup()
    await user.click(screen.getByRole('tab', { name: /registrarse/i }))
    await waitFor(() => {
      expect(screen.getByText(/solo para estudiantes/i)).toBeInTheDocument()
    })
  })

  it('muestra campos del formulario de registro', async () => {
    renderLogin()
    const user = userEvent.setup()
    await user.click(screen.getByRole('tab', { name: /registrarse/i }))
    await waitFor(() => {
      expect(screen.getByPlaceholderText('Juan Pérez Quispe')).toBeInTheDocument()
      expect(screen.getByPlaceholderText('Ingeniería de Sistemas')).toBeInTheDocument()
    })
  })

  it('muestra el botón Crear mi cuenta', async () => {
    renderLogin()
    const user = userEvent.setup()
    await user.click(screen.getByRole('tab', { name: /registrarse/i }))
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /crear mi cuenta/i })).toBeInTheDocument()
    })
  })

  it('llama a register API y navega en registro exitoso', async () => {
    vi.mocked(authApi.register).mockResolvedValueOnce({
      access_token: 'tok456',
      role: 'student',
      full_name: 'Juan Pérez',
    })
    renderLogin()
    const user = userEvent.setup()
    await user.click(screen.getByRole('tab', { name: /registrarse/i }))

    await waitFor(() => screen.getByPlaceholderText('Juan Pérez Quispe'))

    await user.type(screen.getByPlaceholderText('Juan Pérez Quispe'), 'Juan Pérez')

    // Todos los inputs de email del formulario
    const emailInputs = screen.getAllByPlaceholderText('usuario@unsch.edu.pe')
    await user.type(emailInputs[emailInputs.length - 1], 'juan@unsch.edu.pe')

    const pwInputs = screen.getAllByPlaceholderText('••••••••')
    await user.type(pwInputs[pwInputs.length - 2], 'Pass2026!')
    await user.type(pwInputs[pwInputs.length - 1], 'Pass2026!')

    await user.type(screen.getByPlaceholderText('Ingeniería de Sistemas'), 'Ing. Sistemas')
    await user.type(screen.getByPlaceholderText('2024'), '2023')
    await user.type(screen.getByPlaceholderText('3'), '4')

    await user.click(screen.getByRole('button', { name: /crear mi cuenta/i }))

    await waitFor(() => {
      expect(authApi.register).toHaveBeenCalled()
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard')
    })
  })

  it('muestra error cuando las contraseñas no coinciden', async () => {
    renderLogin()
    const user = userEvent.setup()
    await user.click(screen.getByRole('tab', { name: /registrarse/i }))

    await waitFor(() => screen.getByPlaceholderText('Juan Pérez Quispe'))

    await user.type(screen.getByPlaceholderText('Juan Pérez Quispe'), 'María')
    const emailInputs = screen.getAllByPlaceholderText('usuario@unsch.edu.pe')
    await user.type(emailInputs[emailInputs.length - 1], 'maria@unsch.edu.pe')

    const pwInputs = screen.getAllByPlaceholderText('••••••••')
    await user.type(pwInputs[pwInputs.length - 2], 'Pass2026!')
    await user.type(pwInputs[pwInputs.length - 1], 'Diferente1!')

    await user.type(screen.getByPlaceholderText('Ingeniería de Sistemas'), 'Contabilidad')
    await user.type(screen.getByPlaceholderText('2024'), '2023')
    await user.type(screen.getByPlaceholderText('3'), '2')

    await user.click(screen.getByRole('button', { name: /crear mi cuenta/i }))
    await waitFor(() => {
      expect(screen.getByText(/contraseñas no coinciden/i)).toBeInTheDocument()
    })
  })
})
