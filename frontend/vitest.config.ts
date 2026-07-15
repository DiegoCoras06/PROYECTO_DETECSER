import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import path from 'path'

// Ruta absoluta real para evitar problemas de resolución con el symlink P:\
const ROOT = path.resolve(__dirname)

export default defineConfig({
  plugins: [react()],
  test: {
    // isolate:false → todo en un proceso, evita el bug de IPC en paths con espacios
    isolate: false,
    environment: 'jsdom',
    globals: true,
    // Ruta absoluta para que Vite no tenga que resolver desde el symlink
    setupFiles: [path.join(ROOT, 'src/__tests__/setup.ts')],
    testTimeout: 30000,
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html'],
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/__tests__/**', 'src/main.tsx'],
    },
  },
  resolve: {
    alias: { '@': path.join(ROOT, 'src') },
  },
})
