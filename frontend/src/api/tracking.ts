import { apiClient } from './client'
import type { AttendanceRecord, AttendanceStatus, Grade } from '../types'

export async function registerAttendance(payload: {
  course_id: number
  date: string
  records: { student_id: number; status: AttendanceStatus }[]
}): Promise<AttendanceRecord[]> {
  const { data } = await apiClient.post<AttendanceRecord[]>('/tracking/attendance', payload)
  return data
}

export async function getAttendance(courseId: number, date?: string): Promise<AttendanceRecord[]> {
  const { data } = await apiClient.get<AttendanceRecord[]>('/tracking/attendance', {
    params: { course_id: courseId, date_filter: date },
  })
  return data
}

export async function getGrade(studentId: number, courseId: number): Promise<Grade> {
  const { data } = await apiClient.get<Grade>(`/tracking/grades/${studentId}/${courseId}`)
  return data
}

export async function updateGrade(
  studentId: number, courseId: number,
  payload: { partial1?: number; partial2?: number; final_exam?: number }
): Promise<Grade> {
  const { data } = await apiClient.put<Grade>(`/tracking/grades/${studentId}/${courseId}`, payload)
  return data
}
