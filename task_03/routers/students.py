from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models import Attendance, Student
from schemas import StudentUpdate
from serialize import attendance_json, student_json

router = APIRouter(prefix="/api/students", tags=["students"])


def find_student(db: Session, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.get("/{student_id}")
def get_student(student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = db.scalar(
        select(Student).where(Student.id == student_id).options(selectinload(Student.course))
    )
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student_json(student, with_course=True)


@router.patch("/{student_id}")
def update_student(body: StudentUpdate, student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = find_student(db, student_id)
    changes = body.model_dump(exclude_unset=True)

    if "email" in changes:
        taken = db.scalar(
            select(Student).where(Student.email == changes["email"], Student.id != student_id)
        )
        if taken:
            raise HTTPException(status_code=409, detail="A student with this email already exists")
    if "student_number" in changes:
        taken = db.scalar(
            select(Student).where(
                Student.student_number == changes["student_number"],
                Student.id != student_id,
            )
        )
        if taken:
            raise HTTPException(
                status_code=409,
                detail="A student with this student number already exists",
            )

    for key, value in changes.items():
        setattr(student, key, value)
    db.commit()
    db.refresh(student)
    return student_json(student)


@router.delete("/{student_id}", status_code=204)
def delete_student(student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = db.scalar(
        select(Student)
        .where(Student.id == student_id)
        .options(selectinload(Student.attendances))
    )
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete(student)
    db.commit()
    return Response(status_code=204)


@router.get("/{student_id}/attendances")
def list_attendances(student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_student(db, student_id)
    records = db.scalars(
        select(Attendance)
        .where(Attendance.student_id == student_id)
        .options(selectinload(Attendance.session))
        .order_by(Attendance.id)
    ).all()
    return [attendance_json(record, with_session=True) for record in records]
