import { apiClient } from './client'
import type { Course } from '../types'

export async function listCourses(): Promise<Course[]> {
  const { data } = await apiClient.get<Course[]>('/courses')
  return data
}

export async function createCourse(payload: {
  code: string; name: string; credits: number; semester: string; teacher_id?: number
}): Promise<Course> {
  const { data } = await apiClient.post<Course>('/courses', payload)
  return data
}

export async function enrollStudent(courseId: number, studentId: number): Promise<void> {
  await apiClient.post(`/courses/${courseId}/enroll`, { student_id: studentId })
}
