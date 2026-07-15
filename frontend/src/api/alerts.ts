import { apiClient } from './client'
import type { Alert, RiskLevel } from '../types'

export async function listAlerts(filters?: { is_managed?: boolean; risk_level?: RiskLevel }): Promise<Alert[]> {
  const { data } = await apiClient.get<Alert[]>('/alerts', { params: filters })
  return data
}

export async function manageAlert(id: number, observation?: string): Promise<Alert> {
  const { data } = await apiClient.patch<Alert>(`/alerts/${id}/manage`, { observation })
  return data
}
