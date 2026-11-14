from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models import Attendance, Session as ClassSession, Student
from schemas import AttendanceWrite
from serialize import attendance_json, session_json

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


def find_session(db: Session, session_id: int) -> ClassSession:
    class_session = db.get(ClassSession, session_id)
    if class_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return class_session


@router.get("/{session_id}")
def get_session(session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    class_session = db.scalar(
        select(ClassSession)
        .where(ClassSession.id == session_id)
        .options(selectinload(ClassSession.course), selectinload(ClassSession.attendances))
    )
    if class_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session_json(class_session, with_count=True, with_course=True)


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    class_session = db.scalar(
        select(ClassSession)
        .where(ClassSession.id == session_id)
        .options(selectinload(ClassSession.attendances))
    )
    if class_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(class_session)
    db.commit()
    return Response(status_code=204)


@router.get("/{session_id}/attendances")
def list_attendances(session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_session(db, session_id)
    records = db.scalars(
        select(Attendance)
        .where(Attendance.session_id == session_id)
        .options(selectinload(Attendance.student))
        .order_by(Attendance.id)
    ).all()
    return [attendance_json(record, with_student=True) for record in records]


@router.post("/{session_id}/attendances", status_code=201)
def create_attendance(
    body: AttendanceWrite,
    session_id: int = Path(gt=0),
    db: Session = Depends(get_db),
):
    class_session = find_session(db, session_id)
    student = db.get(Student, body.student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    if student.course_id != class_session.course_id:
        raise HTTPException(status_code=400, detail="Student is not enrolled in this session's course")

    existing = db.scalar(
        select(Attendance).where(
            Attendance.student_id == body.student_id,
            Attendance.session_id == session_id,
        )
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Attendance for this student and session already exists",
        )

    attendance = Attendance(
        student_id=body.student_id,
        session_id=session_id,
        status=body.status.value,
        note=body.note,
    )
    db.add(attendance)
    db.commit()
    db.refresh(attendance)
    attendance.student = student
    return attendance_json(attendance, with_student=True)
