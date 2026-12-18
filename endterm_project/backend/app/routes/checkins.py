from datetime import date

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from app.access import owned_habit
from app.auth_service import require_user
from app.db import db_session
from app.errors import ApiError
from app.models import Checkin, User
from app.parsing import parse_checkin_fields, read_json
from app.serialize import checkin_json, page_meta
from app.streaks import list_checkin_rows
from app.validate import (
    like_pattern,
    order_sql,
    parse_page,
    parse_search,
    parse_sort,
    path_id,
    require_query_date,
    utc_now,
)

router = APIRouter(prefix="/habits", tags=["Check-ins"])

CHECKIN_SORTS = {
    "checked_on": "checked_on",
    "created_at": "created_at",
}


def duplicate_day(error):
    raise ApiError(409, "Already checked in on this date.") from error


async def day_taken(session, habit_id, day, ignore_id=None):
    stmt = select(Checkin.id).where(Checkin.habit_id == habit_id, Checkin.checked_on == day)
    if ignore_id is not None:
        stmt = stmt.where(Checkin.id != ignore_id)
    return await session.scalar(stmt) is not None


@router.get("/{habit_id}/checkins", summary="List check-ins for one of your habits")
async def list_checkins(
    habit_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    parsed = path_id(habit_id, "Habit id")
    await owned_habit(session, user, parsed, write=False)
    page, page_size = parse_page(request)
    sort, order = parse_sort(request, CHECKIN_SORTS, "checked_on", "desc")
    q = parse_search(request)
    from_date = require_query_date(request.query_params.get("from"), "from")
    to_date = require_query_date(request.query_params.get("to"), "to")
    if from_date and to_date and from_date > to_date:
        raise ApiError(400, "from must be on or before to.")
    clauses = ["habit_id = :habit_id"]
    params = {}
    pattern = like_pattern(q) if q else None
    if pattern:
        clauses.append("COALESCE(note, '') LIKE :like")
        params["like"] = pattern
    if from_date:
        clauses.append("checked_on >= :from_date")
        params["from_date"] = from_date
    if to_date:
        clauses.append("checked_on <= :to_date")
        params["to_date"] = to_date
    rows, total = await list_checkin_rows(
        session,
        parsed,
        where=" AND ".join(clauses),
        params=params,
        order_by=order_sql(CHECKIN_SORTS[sort], order, "id"),
        page=page,
        page_size=page_size,
    )
    return {
        "habit_id": parsed,
        "q": q,
        "from": from_date,
        "to": to_date,
        **page_meta(page, page_size, total, sort, order),
        "checkins": [checkin_json(row) for row in rows],
    }


@router.post("/{habit_id}/checkins", status_code=201, summary="Log a day")
async def create_checkin(
    habit_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    habit = await owned_habit(session, user, path_id(habit_id, "Habit id"), write=True)
    fields = parse_checkin_fields(await read_json(request), partial=False)
    day = date.fromisoformat(fields["checked_on"])
    if await day_taken(session, habit.id, day):
        raise ApiError(409, "Already checked in on this date.")
    now = utc_now()
    checkin = Checkin(
        habit_id=habit.id,
        checked_on=day,
        note=fields["note"],
        created_at=now,
        updated_at=now,
    )
    session.add(checkin)
    try:
        await session.flush()
    except IntegrityError as error:
        duplicate_day(error)
    return checkin_json(checkin)


@router.patch("/{habit_id}/checkins/{checkin_id}", summary="Edit a check-in")
async def patch_checkin(
    habit_id: str,
    checkin_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    habit = await owned_habit(session, user, path_id(habit_id, "Habit id"), write=True)
    parsed_checkin = path_id(checkin_id, "Check-in id")
    checkin = await session.get(Checkin, parsed_checkin)
    if checkin is None or checkin.habit_id != habit.id:
        raise ApiError(404, "Check-in not found.")
    body = await read_json(request)
    if not any(key in body for key in ("note", "checked_on")):
        raise ApiError(400, "Provide note or checked_on to update.")
    fields = parse_checkin_fields(body, partial=True)
    if "checked_on" in fields:
        day = date.fromisoformat(fields["checked_on"])
        if await day_taken(session, habit.id, day, ignore_id=checkin.id):
            raise ApiError(409, "Already checked in on this date.")
        checkin.checked_on = day
    if "note" in fields:
        checkin.note = fields["note"]
    checkin.updated_at = utc_now()
    try:
        await session.flush()
    except IntegrityError as error:
        duplicate_day(error)
    return checkin_json(checkin)


@router.delete("/{habit_id}/checkins/{checkin_id}", status_code=204, summary="Delete a check-in")
async def delete_checkin(
    habit_id: str,
    checkin_id: str,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    habit = await owned_habit(session, user, path_id(habit_id, "Habit id"), write=True)
    checkin = await session.get(Checkin, path_id(checkin_id, "Check-in id"))
    if checkin is None or checkin.habit_id != habit.id:
        raise ApiError(404, "Check-in not found.")
    await session.delete(checkin)
    await session.flush()
    return Response(status_code=204)
