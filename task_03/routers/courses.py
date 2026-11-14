from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models import Course, Session as ClassSession, Student
from schemas import CourseWrite, SessionWrite, StudentWrite
from serialize import as_utc, course_json, session_json, student_json

router = APIRouter(prefix="/api/courses", tags=["courses"])


def find_course(db: Session, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.get("")
def list_courses(db: Session = Depends(get_db)):
    courses = db.scalars(
        select(Course)
        .options(selectinload(Course.students), selectinload(Course.sessions))
        .order_by(Course.id)
    ).all()
    return [course_json(course, with_count=True) for course in courses]


@router.post("", status_code=201)
def create_course(body: CourseWrite, db: Session = Depends(get_db)):
    existing = db.scalar(select(Course).where(Course.code == body.code))
    if existing:
        raise HTTPException(status_code=409, detail="A course with this code already exists")

    course = Course(name=body.name, code=body.code, description=body.description)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course_json(course)


@router.get("/{course_id}")
def get_course(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(selectinload(Course.students), selectinload(Course.sessions))
    )
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_json(course, with_count=True)


@router.put("/{course_id}")
def update_course(body: CourseWrite, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = find_course(db, course_id)
    duplicate = db.scalar(select(Course).where(Course.code == body.code, Course.id != course_id))
    if duplicate:
        raise HTTPException(status_code=409, detail="A course with this code already exists")

    course.name = body.name
    course.code = body.code
    course.description = body.description
    db.commit()
    db.refresh(course)
    return course_json(course)


@router.delete("/{course_id}", status_code=204)
def delete_course(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = db.scalar(
        select(Course)
        .where(Course.id == course_id)
        .options(
            selectinload(Course.students).selectinload(Student.attendances),
            selectinload(Course.sessions).selectinload(ClassSession.attendances),
        )
    )
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    db.delete(course)
    db.commit()
    return Response(status_code=204)


@router.get("/{course_id}/students")
def list_students(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    students = db.scalars(
        select(Student).where(Student.course_id == course_id).order_by(Student.id)
    ).all()
    return [student_json(student) for student in students]


@router.post("/{course_id}/students", status_code=201)
def create_student(body: StudentWrite, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    if db.scalar(select(Student).where(Student.email == body.email)):
        raise HTTPException(status_code=409, detail="A student with this email already exists")
    if db.scalar(select(Student).where(Student.student_number == body.student_number)):
        raise HTTPException(status_code=409, detail="A student with this student number already exists")

    student = Student(
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        student_number=body.student_number,
        course_id=course_id,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student_json(student)


@router.get("/{course_id}/sessions")
def list_sessions(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    sessions = db.scalars(
        select(ClassSession)
        .where(ClassSession.course_id == course_id)
        .options(selectinload(ClassSession.attendances))
        .order_by(ClassSession.date)
    ).all()
    return [session_json(session, with_count=True) for session in sessions]


@router.post("/{course_id}/sessions", status_code=201)
def create_session(body: SessionWrite, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    session = ClassSession(topic=body.topic, date=as_utc(body.date), course_id=course_id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session_json(session)
