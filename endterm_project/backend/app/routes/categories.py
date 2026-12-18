from fastapi import APIRouter, Depends, Request
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from app.access import owned_category
from app.auth_service import require_user
from app.db import db_session
from app.errors import ApiError
from app.models import Category, Habit, User
from app.parsing import parse_category_fields, read_json
from app.serialize import category_json, page_meta
from app.validate import like_pattern, parse_page, parse_search, parse_sort, utc_now

router = APIRouter(prefix="/categories", tags=["Categories"])

CATEGORY_SORTS = {
    "name": "name",
    "created_at": "created_at",
    "habit_count": "habit_count",
}


def duplicate_category(error):
    raise ApiError(409, "You already have a category with this name.") from error


async def count_habits(session, category_id):
    total = await session.scalar(
        select(func.count()).select_from(Habit).where(Habit.category_id == category_id)
    )
    return int(total or 0)


@router.get("", summary="List your categories")
async def list_categories(
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    page, page_size = parse_page(request)
    sort, order = parse_sort(request, CATEGORY_SORTS, "name", "asc")
    q = parse_search(request)
    habit_count = func.count(Habit.id).label("habit_count")
    filters = [Category.user_id == user.id]
    pattern = like_pattern(q) if q else None
    if pattern:
        filters.append(or_(Category.name.like(pattern), Category.description.like(pattern)))
    count_stmt = select(func.count()).select_from(Category).where(*filters)
    total = int(await session.scalar(count_stmt) or 0)
    columns = {
        "name": Category.name,
        "created_at": Category.created_at,
        "habit_count": habit_count,
    }
    column = columns[sort]
    direction = column.asc() if order == "asc" else column.desc()
    tie = Category.id.asc() if order == "asc" else Category.id.desc()
    stmt = (
        select(Category, habit_count)
        .outerjoin(Habit, Habit.category_id == Category.id)
        .where(*filters)
        .group_by(Category.id)
        .order_by(direction, tie)
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    rows = (await session.execute(stmt)).all()
    return {
        "q": q,
        **page_meta(page, page_size, total, sort, order),
        "categories": [category_json(category, int(count or 0)) for category, count in rows],
    }


@router.post("", status_code=201, summary="Create a category")
async def create_category(
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    body = await read_json(request)
    fields = parse_category_fields(body, partial=False)
    existing = await session.scalar(
        select(Category.id).where(Category.user_id == user.id, Category.name == fields["name"])
    )
    if existing is not None:
        raise ApiError(409, "You already have a category with this name.")
    now = utc_now()
    category = Category(
        user_id=user.id,
        name=fields["name"],
        description=fields["description"],
        created_at=now,
        updated_at=now,
    )
    session.add(category)
    try:
        await session.flush()
    except IntegrityError as error:
        duplicate_category(error)
    return category_json(category, 0)


@router.get("/{category_id}", summary="Read one of your categories")
async def get_category(
    category_id: str,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    from app.validate import path_id

    category = await owned_category(session, user, path_id(category_id, "Category id"), write=False)
    return category_json(category, await count_habits(session, category.id))


@router.patch("/{category_id}", summary="Update one of your categories")
async def patch_category(
    category_id: str,
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    from app.validate import path_id

    category = await owned_category(session, user, path_id(category_id, "Category id"), write=True)
    body = await read_json(request)
    if not any(key in body for key in ("name", "description")):
        raise ApiError(400, "Provide a field to update.")
    fields = parse_category_fields(body, partial=True)
    if "name" in fields and fields["name"] != category.name:
        existing = await session.scalar(
            select(Category.id).where(
                Category.user_id == user.id,
                Category.name == fields["name"],
                Category.id != category.id,
            )
        )
        if existing is not None:
            raise ApiError(409, "You already have a category with this name.")
        category.name = fields["name"]
    if "description" in fields:
        category.description = fields["description"]
    category.updated_at = utc_now()
    try:
        await session.flush()
    except IntegrityError as error:
        duplicate_category(error)
    return category_json(category, await count_habits(session, category.id))


@router.delete("/{category_id}", status_code=204, summary="Delete one of your categories")
async def delete_category(
    category_id: str,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    from app.validate import path_id

    category = await owned_category(session, user, path_id(category_id, "Category id"), write=True)
    await session.execute(delete(Category).where(Category.id == category.id))
    session.expunge(category)
    await session.flush()
    return Response(status_code=204)
