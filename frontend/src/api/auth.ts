import { apiClient } from './client'
import type { UserRole } from '../types'

export interface LoginResponse {
  access_token: string
  role: UserRole
  full_name: string
}

export interface RegisterPayload {
  email: string
  password: string
  full_name: string
  school_name?: string
  admission_year?: number
  current_cycle?: number
  dni?: string
  phone?: string
}

export async function login(email: string, password: string): Promise<LoginResponse> {
  const { data } = await apiClient.post<LoginResponse>('/auth/login', { email, password })
  return data
}

export async function register(payload: RegisterPayload): Promise<LoginResponse> {
  const { data } = await apiClient.post<LoginResponse>('/auth/register', payload)
  return data
}
