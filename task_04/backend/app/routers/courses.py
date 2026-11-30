from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_user
from ..checks import ensure_course_code, ensure_student_available, find_course
from ..database import commit, get_db
from ..models import ClassSession, Course, Student
from ..schemas import CourseUpdate, CourseWrite, SessionWrite, StudentWrite
from ..serialize import as_utc, course_json, session_json, student_json

router = APIRouter(prefix="/api/courses", tags=["courses"])
protected = [Depends(require_user)]


def courses_query(course_id: int | None = None):
    query = (
        select(Course)
        .options(selectinload(Course.students), selectinload(Course.sessions))
        .order_by(Course.code, Course.id)
    )
    if course_id is not None:
        query = query.where(Course.id == course_id)
    return query


@router.get("")
def list_courses(db: Session = Depends(get_db)):
    courses = db.scalars(courses_query()).all()
    return [course_json(course, with_count=True) for course in courses]


@router.get("/{course_id}")
def get_course(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = db.scalar(courses_query(course_id))
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_json(course, with_count=True)


@router.post("", status_code=201, dependencies=protected)
def create_course(body: CourseWrite, db: Session = Depends(get_db)):
    ensure_course_code(db, body.code)
    course = Course(name=body.name, code=body.code, description=body.description)
    db.add(course)
    commit(db, "A course with this code already exists")
    db.refresh(course)
    return course_json(course)


@router.put("/{course_id}", dependencies=protected)
def replace_course(body: CourseWrite, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = find_course(db, course_id)
    ensure_course_code(db, body.code, ignore_id=course_id)
    course.name = body.name
    course.code = body.code
    course.description = body.description
    commit(db, "A course with this code already exists")
    db.refresh(course)
    return course_json(course)


@router.patch("/{course_id}", dependencies=protected)
def update_course(body: CourseUpdate, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = find_course(db, course_id)
    changes = body.model_dump(exclude_unset=True)
    if "code" in changes:
        ensure_course_code(db, changes["code"], ignore_id=course_id)
    for key, value in changes.items():
        setattr(course, key, value)
    commit(db, "A course with this code already exists")
    db.refresh(course)
    return course_json(course)


@router.delete("/{course_id}", status_code=204, dependencies=protected)
def delete_course(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    course = find_course(db, course_id)
    db.delete(course)
    db.commit()
    return Response(status_code=204)


@router.get("/{course_id}/students", dependencies=protected)
def list_students(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    students = db.scalars(
        select(Student)
        .where(Student.course_id == course_id)
        .order_by(Student.last_name, Student.first_name, Student.id)
    ).all()
    return [student_json(student) for student in students]


@router.post("/{course_id}/students", status_code=201, dependencies=protected)
def create_student(body: StudentWrite, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    ensure_student_available(db, body.email, body.student_number)
    student = Student(
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        student_number=body.student_number,
        course_id=course_id,
    )
    db.add(student)
    commit(db, "A student with this email or student number already exists")
    db.refresh(student)
    return student_json(student)


@router.get("/{course_id}/sessions", dependencies=protected)
def list_sessions(course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    sessions = db.scalars(
        select(ClassSession)
        .where(ClassSession.course_id == course_id)
        .options(selectinload(ClassSession.attendances))
        .order_by(ClassSession.date, ClassSession.id)
    ).all()
    return [session_json(session, with_count=True) for session in sessions]


@router.post("/{course_id}/sessions", status_code=201, dependencies=protected)
def create_session(body: SessionWrite, course_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_course(db, course_id)
    class_session = ClassSession(topic=body.topic, date=as_utc(body.date), course_id=course_id)
    db.add(class_session)
    db.commit()
    db.refresh(class_session)
    return session_json(class_session)
