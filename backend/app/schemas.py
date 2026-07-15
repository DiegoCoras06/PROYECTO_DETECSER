from datetime import datetime, date
from pydantic import BaseModel, EmailStr, ConfigDict

from app.enums import UserRole, AttendanceStatus, RiskLevel, EnrollmentStatus


# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    school_name: str | None = None
    admission_year: int | None = None
    current_cycle: int | None = None
    dni: str | None = None
    phone: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    full_name: str


# ---------- Users ----------
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


# ---------- Students ----------
class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    code: str
    school_name: str
    admission_year: int
    current_cycle: int
    dni: str | None = None
    phone: str | None = None
    full_name: str | None = None
    email: str | None = None
    latest_risk_level: RiskLevel | None = None


class StudentHistoryOut(BaseModel):
    student: StudentOut
    attendance: list["AttendanceOut"]
    grades: list["GradeOut"]
    attendance_rate: float


# ---------- Courses ----------
class CourseCreate(BaseModel):
    code: str
    name: str
    credits: int
    semester: str
    teacher_id: int | None = None


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    credits: int
    semester: str
    teacher_id: int | None = None
    teacher_name: str | None = None
    is_active: bool


class EnrollRequest(BaseModel):
    student_id: int


# ---------- Attendance ----------
class AttendanceItem(BaseModel):
    student_id: int
    status: AttendanceStatus


class AttendanceBulkCreate(BaseModel):
    course_id: int
    date: date
    records: list[AttendanceItem]


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    course_id: int
    date: date
    status: AttendanceStatus


# ---------- Grades ----------
class GradeUpdate(BaseModel):
    partial1: float | None = None
    partial2: float | None = None
    final_exam: float | None = None


class GradeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    course_id: int
    partial1: float | None
    partial2: float | None
    final_exam: float | None
    average: float | None
    is_approved: bool | None
    updated_at: datetime


# ---------- Risk ----------
class RiskPredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    id: int
    student_id: int
    probability: float
    risk_level: RiskLevel
    attendance_rate: float
    grade_average: float
    failed_courses: int
    feature_importances: dict
    model_version: str
    predicted_at: datetime


# ---------- Alerts ----------
class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    student_name: str | None = None
    risk_level: RiskLevel
    message: str
    score: int | None = None
    reason: str | None = None
    recommendation: str | None = None
    is_managed: bool
    observation: str | None
    created_at: datetime


class AlertManage(BaseModel):
    observation: str | None = None


# ---------- Dashboard ----------
class DashboardSummary(BaseModel):
    total_students: int
    total_courses: int
    active_alerts: int
    risk_distribution: dict[str, int]
    recent_alerts: list[AlertOut]
