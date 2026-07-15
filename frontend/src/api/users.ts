import { apiClient } from './client'
import type { User, UserRole } from '../types'

export async function listUsers(): Promise<User[]> {
  const { data } = await apiClient.get<User[]>('/users')
  return data
}

export async function createUser(payload: {
  email: string; password: string; full_name: string; role: UserRole
}): Promise<User> {
  const { data } = await apiClient.post<User>('/users', payload)
  return data
}

export async function toggleUser(id: number): Promise<User> {
  const { data } = await apiClient.patch<User>(`/users/${id}/toggle`)
  return data
}
