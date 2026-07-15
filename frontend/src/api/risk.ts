import { apiClient } from './client'
import type { RiskPrediction } from '../types'

export async function calculateRisk(studentId: number): Promise<RiskPrediction> {
  const { data } = await apiClient.post<RiskPrediction>(`/risk/calculate/${studentId}`)
  return data
}

export async function getRiskHistory(studentId: number): Promise<RiskPrediction[]> {
  const { data } = await apiClient.get<RiskPrediction[]>(`/risk/predictions/${studentId}`)
  return data
}
