from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_user
from ..checks import ensure_attendance_pair, ensure_session_can_move, find_course
from ..database import commit, get_db
from ..models import Attendance, ClassSession
from ..schemas import AttendanceNestedCreate, SessionCreate, SessionUpdate
from ..serialize import as_utc, attendance_json, session_json

router = APIRouter(prefix="/api/sessions", tags=["sessions"], dependencies=[Depends(require_user)])


def find_session(db: Session, session_id: int) -> ClassSession:
    class_session = db.get(ClassSession, session_id)
    if class_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return class_session


def sessions_query(session_id: int | None = None):
    query = (
        select(ClassSession)
        .options(selectinload(ClassSession.course), selectinload(ClassSession.attendances))
        .order_by(ClassSession.date, ClassSession.id)
    )
    if session_id is not None:
        query = query.where(ClassSession.id == session_id)
    return query


def apply_session_changes(db: Session, class_session: ClassSession, changes: dict):
    if "course_id" in changes:
        ensure_session_can_move(db, class_session, changes["course_id"])
    if "date" in changes:
        changes["date"] = as_utc(changes["date"])
    for key, value in changes.items():
        setattr(class_session, key, value)


@router.get("")
def list_sessions(db: Session = Depends(get_db)):
    sessions = db.scalars(sessions_query()).all()
    return [session_json(session, with_count=True, with_course=True) for session in sessions]


@router.post("", status_code=201)
def create_session(body: SessionCreate, db: Session = Depends(get_db)):
    find_course(db, body.course_id)
    class_session = ClassSession(topic=body.topic, date=as_utc(body.date), course_id=body.course_id)
    db.add(class_session)
    db.commit()
    db.refresh(class_session)
    return session_json(class_session)


@router.get("/{session_id}")
def get_session(session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    class_session = db.scalar(sessions_query(session_id))
    if class_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session_json(class_session, with_count=True, with_course=True)


@router.put("/{session_id}")
def replace_session(body: SessionCreate, session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    class_session = find_session(db, session_id)
    apply_session_changes(db, class_session, body.model_dump())
    db.commit()
    db.refresh(class_session)
    return session_json(class_session)


@router.patch("/{session_id}")
def update_session(body: SessionUpdate, session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    class_session = find_session(db, session_id)
    apply_session_changes(db, class_session, body.model_dump(exclude_unset=True))
    db.commit()
    db.refresh(class_session)
    return session_json(class_session)


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    class_session = find_session(db, session_id)
    db.delete(class_session)
    db.commit()
    return Response(status_code=204)


@router.get("/{session_id}/attendances")
def list_attendances(session_id: int = Path(gt=0), db: Session = Depends(get_db)):
    find_session(db, session_id)
    records = db.scalars(
        select(Attendance)
        .where(Attendance.session_id == session_id)
        .options(selectinload(Attendance.student), selectinload(Attendance.session))
        .order_by(Attendance.id)
    ).all()
    return [attendance_json(record) for record in records]


@router.post("/{session_id}/attendances", status_code=201)
def create_attendance(
    body: AttendanceNestedCreate,
    session_id: int = Path(gt=0),
    db: Session = Depends(get_db),
):
    ensure_attendance_pair(db, body.student_id, session_id)
    attendance = Attendance(
        student_id=body.student_id,
        session_id=session_id,
        status=body.status.value,
        note=body.note,
    )
    db.add(attendance)
    commit(db, "Attendance for this student and session already exists")
    db.refresh(attendance)
    loaded = db.scalar(
        select(Attendance)
        .where(Attendance.id == attendance.id)
        .options(selectinload(Attendance.student), selectinload(Attendance.session))
    )
    return attendance_json(loaded)
