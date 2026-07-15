import { apiClient } from './client'

export async function downloadAtRiskReport(format: 'pdf' | 'xlsx'): Promise<void> {
  const response = await apiClient.get('/reports/at-risk', {
    params: { format },
    responseType: 'blob',
  })
  const url = window.URL.createObjectURL(new Blob([response.data]))
  const link = document.createElement('a')
  link.href = url
  link.download = `reporte_estudiantes_riesgo.${format}`
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}
