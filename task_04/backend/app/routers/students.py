from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_user
from ..checks import ensure_student_available, ensure_student_can_move, find_course
from ..database import commit, get_db
from ..models import Attendance, Student
from ..schemas import StudentCreate, StudentUpdate
from ..serialize import attendance_json, student_json

router = APIRouter(prefix="/api/students", tags=["students"], dependencies=[Depends(require_user)])


def find_student(db: Session, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


def apply_student_changes(db: Session, student: Student, changes: dict):
    if "email" in changes or "student_number" in changes:
        ensure_student_available(
            db,
            changes.get("email", student.email),
            changes.get("student_number", student.student_number),
            ignore_id=student.id,
        )
    if "course_id" in changes:
        ensure_student_can_move(db, student, changes["course_id"])
    for key, value in changes.items():
        setattr(student, key, value)


@router.get("")
def list_students(db: Session = Depends(get_db)):
    students = db.scalars(select(Student).order_by(Student.last_name, Student.first_name, Student.id)).all()
    return [student_json(student) for student in students]


@router.post("", status_code=201)
def create_student(body: StudentCreate, db: Session = Depends(get_db)):
    find_course(db, body.course_id)
    ensure_student_available(db, body.email, body.student_number)
    student = Student(
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        student_number=body.student_number,
        course_id=body.course_id,
    )
    db.add(student)
    commit(db, "A student with this email or student number already exists")
    db.refresh(student)
    return student_json(student)


@router.get("/{student_id}")
def get_student(student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = db.scalar(
        select(Student).where(Student.id == student_id).options(selectinload(Student.course))
    )
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student_json(student, with_course=True)


@router.put("/{student_id}")
def replace_student(body: StudentCreate, student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = find_student(db, student_id)
    apply_student_changes(db, student, body.model_dump())
    commit(db, "A student with this email or student number already exists")
    db.refresh(student)
    return student_json(student)


@router.patch("/{student_id}")
def update_student(body: StudentUpdate, student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = find_student(db, student_id)
    apply_student_changes(db, student, body.model_dump(exclude_unset=True))
    commit(db, "A student with this email or student number already exists")
    db.refresh(student)
    return student_json(student)


@router.delete("/{student_id}", status_code=204)
def delete_student(student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    student = find_student(db, student_id)
    db.delete(student)
    db.commit()
    return Response(status_code=204)


@router.get("/{student_id}/attendances")
def list_attendances(student_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_student(db, student_id)
    records = db.scalars(
        select(Attendance)
        .where(Attendance.student_id == student_id)
        .options(selectinload(Attendance.student), selectinload(Attendance.session))
        .order_by(Attendance.id)
    ).all()
    return [attendance_json(record) for record in records]
