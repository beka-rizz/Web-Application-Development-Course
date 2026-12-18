from collections.abc import Mapping
from datetime import date, datetime


def as_int(value):
    if value is None:
        return 0
    return int(value)


def as_date(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)[:10]


def as_timestamp(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def field(row, name):
    if isinstance(row, Mapping):
        return row[name]
    return getattr(row, name)


def page_meta(page, page_size, total, sort, order):
    pages = 0 if total == 0 else (total + page_size - 1) // page_size
    return {
        "sort": sort,
        "order": order,
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": pages,
    }


def user_json(user):
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "created_at": as_timestamp(user.created_at),
    }


def category_json(category, habit_count):
    return {
        "id": category.id,
        "name": category.name,
        "description": category.description,
        "habit_count": habit_count,
        "created_at": as_timestamp(category.created_at),
        "updated_at": as_timestamp(category.updated_at),
    }


def habit_json(row, *, public=False, viewer_id=None):
    category = None
    if field(row, "category_id") is not None:
        category = {"id": field(row, "category_id"), "name": field(row, "category_name")}
    data = {
        "id": field(row, "id"),
        "name": field(row, "name"),
        "description": field(row, "description"),
        "visibility": field(row, "visibility"),
        "category": category,
        "created_at": as_timestamp(field(row, "created_at")),
        "updated_at": as_timestamp(field(row, "updated_at")),
        "current_streak": as_int(field(row, "current_streak")),
        "longest_streak": as_int(field(row, "longest_streak")),
        "total_checkins": as_int(field(row, "total_checkins")),
        "last_checkin": as_date(field(row, "last_checkin")),
        "checked_in_on": bool(as_int(field(row, "checked_in_on"))),
    }
    if public:
        data["owner"] = {"display_name": field(row, "owner_name")}
        owner_id = field(row, "user_id")
        data["owned"] = viewer_id is not None and owner_id == viewer_id
    return data


def checkin_json(row, *, include_note=True):
    data = {
        "id": field(row, "id"),
        "habit_id": field(row, "habit_id"),
        "checked_on": as_date(field(row, "checked_on")),
    }
    if include_note:
        data["note"] = field(row, "note")
    if _has(row, "created_at"):
        data["created_at"] = as_timestamp(field(row, "created_at"))
    if _has(row, "updated_at"):
        data["updated_at"] = as_timestamp(field(row, "updated_at"))
    return data


def _has(row, name):
    if isinstance(row, Mapping):
        return name in row.keys()
    return hasattr(row, name)


def public_checkin_json(row):
    return {"checked_on": as_date(field(row, "checked_on"))}
