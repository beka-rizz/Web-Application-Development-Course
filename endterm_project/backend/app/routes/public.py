from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth_service import optional_user
from app.db import db_session
from app.errors import ApiError
from app.models import Habit, User
from app.serialize import habit_json, page_meta
from app.streaks import PUBLIC_SORTS, habit_stats, habit_where, list_habit_rows
from app.validate import order_sql, parse_page, parse_search, parse_sort, path_id, require_as_of

router = APIRouter(prefix="/public", tags=["Public"])


@router.get("/habits", summary="Browse habits people have published")
async def public_habits(
    request: Request,
    session: AsyncSession = Depends(db_session),
    viewer: User | None = Depends(optional_user),
):
    as_of = require_as_of(request.query_params.get("as_of"))
    page, page_size = parse_page(request)
    sort, order = parse_sort(request, PUBLIC_SORTS, "current_streak", "desc")
    q = parse_search(request)
    where, params = habit_where(public=True, q=q, search_owner=True)
    rows, total = await list_habit_rows(
        session,
        as_of=as_of,
        where=where,
        params=params,
        order_by=order_sql(PUBLIC_SORTS[sort], order, "h.id"),
        page=page,
        page_size=page_size,
    )
    viewer_id = None if viewer is None else viewer.id
    return {
        "as_of": as_of,
        "q": q,
        **page_meta(page, page_size, total, sort, order),
        "habits": [habit_json(row, public=True, viewer_id=viewer_id) for row in rows],
    }


@router.get("/habits/{habit_id}", summary="Read a published habit without its notes")
async def public_habit(
    habit_id: str,
    request: Request,
    session: AsyncSession = Depends(db_session),
    viewer: User | None = Depends(optional_user),
):
    parsed = path_id(habit_id, "Habit id")
    habit = await session.get(Habit, parsed)
    if habit is None or habit.visibility != "public":
        raise ApiError(404, "Habit not found.")
    stats = await habit_stats(
        session,
        parsed,
        require_as_of(request.query_params.get("as_of")),
        hide_notes=True,
    )
    if stats is None:
        raise ApiError(404, "Habit not found.")
    stats["owned"] = viewer is not None and viewer.id == habit.user_id
    return stats
