export type UserRole = 'admin' | 'teacher' | 'student'
export type RiskLevel = 'low' | 'medium' | 'high'
export type AttendanceStatus = 'present' | 'absent' | 'late'
export type EnrollmentStatus = 'active' | 'withdrawn' | 'completed'

export interface User {
  id: number
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  created_at: string
}

export interface Student {
  id: number
  user_id: number
  code: string
  school_name: string
  admission_year: number
  current_cycle: number
  dni?: string | null
  phone?: string | null
  full_name?: string | null
  email?: string | null
  latest_risk_level?: RiskLevel | null
}

export interface Course {
  id: number
  code: string
  name: string
  credits: number
  semester: string
  teacher_id?: number | null
  teacher_name?: string | null
  is_active: boolean
}

export interface AttendanceRecord {
  id: number
  student_id: number
  course_id: number
  date: string
  status: AttendanceStatus
}

export interface Grade {
  id: number
  student_id: number
  course_id: number
  partial1: number | null
  partial2: number | null
  final_exam: number | null
  average: number | null
  is_approved: boolean | null
  updated_at: string
}

export interface RiskPrediction {
  id: number
  student_id: number
  probability: number
  risk_level: RiskLevel
  attendance_rate: number
  grade_average: number
  failed_courses: number
  feature_importances: Record<string, number>
  model_version: string
  predicted_at: string
}

export interface Alert {
  id: number
  student_id: number
  student_name?: string | null
  risk_level: RiskLevel
  message: string
  score?: number | null
  reason?: string | null
  recommendation?: string | null
  is_managed: boolean
  observation?: string | null
  created_at: string
}

export interface DashboardSummary {
  total_students: number
  total_courses: number
  active_alerts: number
  risk_distribution: Record<RiskLevel, number>
  recent_alerts: Alert[]
}

export interface StudentHistory {
  student: Student
  attendance: AttendanceRecord[]
  grades: Grade[]
  attendance_rate: number
}
