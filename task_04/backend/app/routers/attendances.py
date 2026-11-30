from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_user
from ..checks import ensure_attendance_pair
from ..database import commit, get_db
from ..models import Attendance
from ..schemas import AttendanceCreate, AttendanceReplace, AttendanceUpdate
from ..serialize import attendance_json

router = APIRouter(prefix="/api/attendances", tags=["attendances"], dependencies=[Depends(require_user)])


def attendance_query(attendance_id: int | None = None):
    query = (
        select(Attendance)
        .options(selectinload(Attendance.student), selectinload(Attendance.session))
        .order_by(Attendance.id)
    )
    if attendance_id is not None:
        query = query.where(Attendance.id == attendance_id)
    return query


def load_attendance(db: Session, attendance_id: int) -> Attendance:
    attendance = db.scalar(attendance_query(attendance_id))
    if attendance is None:
        raise HTTPException(status_code=404, detail="Attendance not found")
    return attendance


@router.get("")
def list_attendances(db: Session = Depends(get_db)):
    records = db.scalars(attendance_query()).all()
    return [attendance_json(record) for record in records]


@router.post("", status_code=201)
def create_attendance(body: AttendanceCreate, db: Session = Depends(get_db)):
    ensure_attendance_pair(db, body.student_id, body.session_id)
    attendance = Attendance(
        student_id=body.student_id,
        session_id=body.session_id,
        status=body.status.value,
        note=body.note,
    )
    db.add(attendance)
    commit(db, "Attendance for this student and session already exists")
    db.refresh(attendance)
    return attendance_json(load_attendance(db, attendance.id))


@router.get("/{attendance_id}")
def get_attendance(attendance_id: int = Path(gt=0), db: Session = Depends(get_db)):
    return attendance_json(load_attendance(db, attendance_id))


@router.put("/{attendance_id}")
def replace_attendance(
    body: AttendanceReplace,
    attendance_id: int = Path(gt=0),
    db: Session = Depends(get_db),
):
    attendance = load_attendance(db, attendance_id)
    attendance.status = body.status.value
    attendance.note = body.note
    db.commit()
    db.refresh(attendance)
    return attendance_json(load_attendance(db, attendance.id))


@router.patch("/{attendance_id}")
def update_attendance(
    body: AttendanceUpdate,
    attendance_id: int = Path(gt=0),
    db: Session = Depends(get_db),
):
    attendance = load_attendance(db, attendance_id)
    changes = body.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] is not None:
        changes["status"] = changes["status"].value
    for key, value in changes.items():
        setattr(attendance, key, value)
    db.commit()
    db.refresh(attendance)
    return attendance_json(load_attendance(db, attendance.id))


@router.delete("/{attendance_id}", status_code=204)
def delete_attendance(attendance_id: int = Path(gt=0), db: Session = Depends(get_db)):
    attendance = db.get(Attendance, attendance_id)
    if attendance is None:
        raise HTTPException(status_code=404, detail="Attendance not found")
    db.delete(attendance)
    db.commit()
    return Response(status_code=204)
