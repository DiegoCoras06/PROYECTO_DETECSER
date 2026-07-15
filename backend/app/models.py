from datetime import datetime, date

from sqlalchemy import (
    String, Integer, Float, Boolean, ForeignKey, DateTime, Date, JSON,
    UniqueConstraint, Text, Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import UserRole, EnrollmentStatus, AttendanceStatus, RiskLevel


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(String(20), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["Student"] = relationship(back_populates="user", uselist=False)
    courses_taught: Mapped[list["Course"]] = relationship(back_populates="teacher")


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    school_name: Mapped[str] = mapped_column(String(255), nullable=False)
    admission_year: Mapped[int] = mapped_column(Integer, nullable=False)
    current_cycle: Mapped[int] = mapped_column(Integer, default=1)
    dni: Mapped[str] = mapped_column(String(15), nullable=True)
    phone: Mapped[str] = mapped_column(String(20), nullable=True)

    user: Mapped["User"] = relationship(back_populates="student")
    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="student")
    attendance_records: Mapped[list["Attendance"]] = relationship(back_populates="student")
    grades: Mapped[list["Grade"]] = relationship(back_populates="student")
    risk_predictions: Mapped[list["RiskPrediction"]] = relationship(back_populates="student")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="student")


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    credits: Mapped[int] = mapped_column(Integer, nullable=False)
    semester: Mapped[str] = mapped_column(String(20), nullable=False)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    teacher: Mapped["User"] = relationship(back_populates="courses_taught")
    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="course")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_enrollment_student_course"),
        Index("ix_enrollment_student_id", "student_id"),
        Index("ix_enrollment_course_id", "course_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    status: Mapped[EnrollmentStatus] = mapped_column(String(20), default=EnrollmentStatus.ACTIVE)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["Student"] = relationship(back_populates="enrollments")
    course: Mapped["Course"] = relationship(back_populates="enrollments")


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", "date", name="uq_attendance_student_course_date"),
        # Índice compuesto: la query más frecuente filtra por student_id y ordena por date DESC
        Index("ix_attendance_student_date", "student_id", "date"),
        Index("ix_attendance_course_date", "course_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)  # type: ignore
    status: Mapped[AttendanceStatus] = mapped_column(String(20), nullable=False)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["Student"] = relationship(back_populates="attendance_records")
    course: Mapped["Course"] = relationship()


class Grade(Base):
    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_grade_student_course"),
        Index("ix_grade_student_id", "student_id"),
        Index("ix_grade_course_id", "course_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    partial1: Mapped[float | None] = mapped_column(Float, nullable=True)
    partial2: Mapped[float | None] = mapped_column(Float, nullable=True)
    final_exam: Mapped[float | None] = mapped_column(Float, nullable=True)
    average: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_approved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    student: Mapped["Student"] = relationship(back_populates="grades")
    course: Mapped["Course"] = relationship()

    def compute_average(self) -> None:
        """RN: average = p1*0.3 + p2*0.3 + final*0.4 (solo si las 3 notas existen)."""
        if self.partial1 is not None and self.partial2 is not None and self.final_exam is not None:
            self.average = round(self.partial1 * 0.3 + self.partial2 * 0.3 + self.final_exam * 0.4, 2)
            self.is_approved = self.average >= 11
        else:
            self.average = None
            self.is_approved = None


class RiskPrediction(Base):
    __tablename__ = "risk_predictions"
    __table_args__ = (
        # Índice compuesto: la subquery del dashboard filtra student_id y max(predicted_at)
        Index("ix_riskpred_student_predicted", "student_id", "predicted_at"),
        Index("ix_riskpred_risk_level", "risk_level"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[RiskLevel] = mapped_column(String(10), nullable=False)
    attendance_rate: Mapped[float] = mapped_column(Float, nullable=False)
    grade_average: Mapped[float] = mapped_column(Float, nullable=False)
    failed_courses: Mapped[int] = mapped_column(Integer, nullable=False)
    feature_importances: Mapped[dict] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    predicted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["Student"] = relationship(back_populates="risk_predictions")


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        # Consultas frecuentes: listar no gestionadas, filtrar por nivel, ordenar por fecha
        Index("ix_alert_student_id", "student_id"),
        Index("ix_alert_is_managed_created", "is_managed", "created_at"),
        Index("ix_alert_risk_level", "risk_level"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    risk_level: Mapped[RiskLevel] = mapped_column(String(10), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_managed: Mapped[bool] = mapped_column(Boolean, default=False)
    observation: Mapped[str | None] = mapped_column(Text, nullable=True)
    managed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    managed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    student: Mapped["Student"] = relationship(back_populates="alerts")
