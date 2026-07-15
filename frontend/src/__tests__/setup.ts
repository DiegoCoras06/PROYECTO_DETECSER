import '@testing-library/jest-dom'
import { vi, beforeAll, afterAll, afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'

// ── Cleanup automático después de cada test ──────────────────────────────────
// Necesario cuando isolate:false para no compartir el DOM entre tests
afterEach(() => {
  cleanup()
})

// ── ResizeObserver (requerido por Recharts en jsdom) ─────────────────────────
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

// ── matchMedia (requerido por algunos componentes UI) ────────────────────────
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})

// ── Silencia console.error de React (warnings de test no relevantes) ─────────
const originalError = console.error.bind(console.error)
beforeAll(() => {
  console.error = (...args: unknown[]) => {
    const msg = typeof args[0] === 'string' ? args[0] : ''
    if (
      msg.includes('Warning:') ||
      msg.includes('ReactDOM.render') ||
      msg.includes('React Router Future Flag')
    ) return
    originalError(...args)
  }
})
afterAll(() => {
  console.error = originalError
})

// ── Mock global de react-hot-toast ───────────────────────────────────────────
vi.mock('react-hot-toast', () => ({
  default: { success: vi.fn(), error: vi.fn() },
  Toaster: () => null,
  toast: { success: vi.fn(), error: vi.fn() },
}))

// NOTA: NO mockeamos react-router-dom aquí globalmente porque
// useNavigate necesita estar dentro de un Router real para funcionar.
// Cada archivo de test que necesite mockear navigate lo hace localmente.
