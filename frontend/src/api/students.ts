import { apiClient } from './client'
import type { Student, StudentHistory } from '../types'

export async function listStudents(): Promise<Student[]> {
  const { data } = await apiClient.get<Student[]>('/students')
  return data
}

export async function getStudent(id: number): Promise<Student> {
  const { data } = await apiClient.get<Student>(`/students/${id}`)
  return data
}

export async function getStudentHistory(id: number): Promise<StudentHistory> {
  const { data } = await apiClient.get<StudentHistory>(`/students/${id}/history`)
  return data
}
