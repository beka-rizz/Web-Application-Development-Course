from fastapi import APIRouter, Depends, Request
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from app.access import assignable_category, owned_category, owned_habit
from app.auth_service import require_user
from app.db import db_session
from app.errors import ApiError
from app.models import Habit, User
from app.parsing import parse_habit_fields, read_json
from app.serialize import habit_json, page_meta
from app.streaks import HABIT_SORTS, habit_row, habit_stats, habit_where, list_habit_rows
from app.validate import (
    optional_query_id,
    order_sql,
    parse_choice,
    parse_page,
    parse_search,
    parse_sort,
    path_id,
    require_as_of,
    utc_now,
)

router = APIRouter(prefix="/habits", tags=["Habits"])


async def apply_fields(session, user, habit, fields):
    if "name" in fields:
        habit.name = fields["name"]
    if "description" in fields:
        habit.description = fields["description"]
    if "visibility" in fields:
        habit.visibility = fields["visibility"]
    if "category_id" in fields:
        category = await assignable_category(session, user, fields["category_id"])
        habit.category_id = None if category is None else category.id


@router.get("", summary="List your habits")
async def list_habits(
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    as_of = require_as_of(request.query_params.get("as_of"))
    page, page_size = parse_page(request)
    sort, order = parse_sort(request, HABIT_SORTS, "created_at", "desc")
    q = parse_search(request)
    category_id = optional_query_id(request, "category_id", "category_id")
    visibility = parse_choice(request, "visibility", ("private", "public"))
    checked = parse_choice(request, "checked", ("yes", "no"))
    if category_id is not None:
        await owned_category(session, user, category_id, write=False)
    where, params = habit_where(
        user_id=user.id,
        q=q,
        category_id=category_id,
        visibility=visibility,
        checked=checked,
    )
    rows, total = await list_habit_rows(
        session,
        as_of=as_of,
        where=where,
        params=params,
        order_by=order_sql(HABIT_SORTS[sort], order, "h.id"),
        page=page,
        page_size=page_size,
    )
    return {
        "as_of": as_of,
        "q": q,
        "category_id": category_id,
        "visibility": visibility,
        "checked": checked,
        **page_meta(page, page_size, total, sort, order),
        "habits": [habit_json(row) for row in rows],
    }


@router.post("", status_code=201, summary="Create a habit")
async def create_habit(
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    as_of = require_as_of(request.query_params.get("as_of"))
    fields = parse_habit_fields(await read_json(request), partial=False)
    now = utc_now()
    habit = Habit(
        user_id=user.id,
        name=fields["name"],
        description=fields["description"],
        visibility=fields["visibility"],
        created_at=now,
        updated_at=now,
    )
    session.add(habit)
    await apply_fields(session, user, habit, fields)
    await session.flush()
    row = await habit_row(session, habit.id, as_of)
    return habit_json(row)


@router.get("/{habit_id}", summary="Read one of your habits")
async def get_habit(
    habit_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    parsed = path_id(habit_id, "Habit id")
    await owned_habit(session, user, parsed, write=False)
    row = await habit_row(session, parsed, require_as_of(request.query_params.get("as_of")))
    if row is None:
        raise ApiError(404, "Habit not found.")
    return habit_json(row)


@router.patch("/{habit_id}", summary="Update one of your habits")
async def patch_habit(
    habit_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    parsed = path_id(habit_id, "Habit id")
    habit = await owned_habit(session, user, parsed, write=True)
    body = await read_json(request)
    if not any(key in body for key in ("name", "description", "visibility", "category_id")):
        raise ApiError(400, "Provide a field to update.")
    await apply_fields(session, user, habit, parse_habit_fields(body, partial=True))
    habit.updated_at = utc_now()
    await session.flush()
    row = await habit_row(session, habit.id, require_as_of(request.query_params.get("as_of")))
    return habit_json(row)


@router.delete("/{habit_id}", status_code=204, summary="Delete one of your habits")
async def delete_habit(
    habit_id: str,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    habit = await owned_habit(session, user, path_id(habit_id, "Habit id"), write=True)
    await session.execute(delete(Habit).where(Habit.id == habit.id))
    session.expunge(habit)
    await session.flush()
    return Response(status_code=204)


@router.get("/{habit_id}/stats", summary="Streaks and check-in history for one habit")
async def get_stats(
    habit_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    parsed = path_id(habit_id, "Habit id")
    await owned_habit(session, user, parsed, write=False)
    stats = await habit_stats(session, parsed, require_as_of(request.query_params.get("as_of")))
    if stats is None:
        raise ApiError(404, "Habit not found.")
    stats.pop("owner", None)
    return stats
