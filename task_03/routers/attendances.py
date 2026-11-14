from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models import Attendance
from schemas import AttendanceUpdate
from serialize import attendance_json

router = APIRouter(prefix="/api/attendances", tags=["attendances"])


def load_attendance(db: Session, attendance_id: int) -> Attendance:
    attendance = db.scalar(
        select(Attendance)
        .where(Attendance.id == attendance_id)
        .options(selectinload(Attendance.student), selectinload(Attendance.session))
    )
    if attendance is None:
        raise HTTPException(status_code=404, detail="Attendance not found")
    return attendance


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
    return attendance_json(attendance, with_student=True, with_session=True)


@router.delete("/{attendance_id}", status_code=204)
def delete_attendance(attendance_id: int = Path(gt=0), db: Session = Depends(get_db)):
    attendance = db.get(Attendance, attendance_id)
    if attendance is None:
        raise HTTPException(status_code=404, detail="Attendance not found")
    db.delete(attendance)
    db.commit()
    return Response(status_code=204)
