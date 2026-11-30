from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Attendance, ClassSession, Course, Student


def find_course(db: Session, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def ensure_course_code(db: Session, code: str, ignore_id: int | None = None):
    owner = db.scalar(select(Course).where(Course.code == code))
    if owner is not None and owner.id != ignore_id:
        raise HTTPException(status_code=409, detail="A course with this code already exists")


def ensure_student_available(
    db: Session,
    email: str,
    student_number: str,
    ignore_id: int | None = None,
):
    email_owner = db.scalar(select(Student).where(Student.email == email))
    if email_owner is not None and email_owner.id != ignore_id:
        raise HTTPException(status_code=409, detail="A student with this email already exists")
    number_owner = db.scalar(select(Student).where(Student.student_number == student_number))
    if number_owner is not None and number_owner.id != ignore_id:
        raise HTTPException(status_code=409, detail="A student with this student number already exists")


def ensure_student_can_move(db: Session, student: Student, course_id: int):
    if course_id == student.course_id:
        return
    find_course(db, course_id)
    marks = db.scalar(
        select(func.count()).select_from(Attendance).where(Attendance.student_id == student.id)
    )
    if marks:
        raise HTTPException(
            status_code=400,
            detail="Remove this student's attendance records before changing course",
        )


def ensure_session_can_move(db: Session, class_session: ClassSession, course_id: int):
    if course_id == class_session.course_id:
        return
    find_course(db, course_id)
    marks = db.scalar(
        select(func.count()).select_from(Attendance).where(Attendance.session_id == class_session.id)
    )
    if marks:
        raise HTTPException(
            status_code=400,
            detail="Remove this session's attendance records before changing course",
        )


def ensure_attendance_pair(db: Session, student_id: int, session_id: int):
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    class_session = db.get(ClassSession, session_id)
    if class_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if student.course_id != class_session.course_id:
        raise HTTPException(status_code=400, detail="Student is not enrolled in this session's course")
    existing = db.scalar(
        select(Attendance).where(
            Attendance.student_id == student_id,
            Attendance.session_id == session_id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="Attendance for this student and session already exists",
        )
    return student, class_session
