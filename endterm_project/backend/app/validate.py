import re
from datetime import date, datetime, timedelta, timezone

from app.errors import ApiError

DATE_ERROR = "Date must be YYYY-MM-DD, from 2000-01-01 through tomorrow."
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
ID_MAX = 4_294_967_295


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


def today_utc():
    return datetime.now(timezone.utc).date().isoformat()


def add_days(iso_date, days):
    year, month, day = (int(part) for part in iso_date.split("-"))
    return (date(year, month, day) + timedelta(days=days)).isoformat()


def parse_id(value):
    if not re.fullmatch(r"[1-9]\d*", str(value)):
        return None
    number = int(value)
    if number > ID_MAX:
        return None
    return number


def path_id(value, label):
    parsed = parse_id(value)
    if parsed is None:
        raise ApiError(400, f"{label} must be a positive integer.")
    return parsed


def parse_iso_date(value):
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    if parsed.isoformat() != value:
        return None
    return value


def date_in_range(value):
    parsed = parse_iso_date(value)
    if parsed is None:
        return None
    latest = add_days(today_utc(), 1)
    if parsed < "2000-01-01" or parsed > latest:
        return None
    return parsed


def require_as_of(value):
    if value is None or value == "":
        return today_utc()
    parsed = date_in_range(value)
    if parsed is None:
        raise ApiError(400, DATE_ERROR)
    return parsed


def require_body_date(value, default_today=False):
    if value is None or value == "":
        if default_today:
            return today_utc()
        return None
    parsed = date_in_range(value)
    if parsed is None:
        raise ApiError(400, DATE_ERROR)
    return parsed


def require_query_date(value, field):
    if value is None or value == "":
        return None
    parsed = date_in_range(value)
    if parsed is None:
        raise ApiError(400, f"{field} must be YYYY-MM-DD, from 2000-01-01 through tomorrow.")
    return parsed


def parse_text(value, field, max_length, required, allow_newlines=False):
    if value is None:
        if required:
            raise ApiError(400, f"{field} is required.")
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"{field} must be a string.")
    trimmed = value.strip()
    if not trimmed:
        if required:
            raise ApiError(400, f"{field} is required.")
        return None
    if len(trimmed) > max_length:
        raise ApiError(400, f"{field} must be {max_length} characters or fewer.")
    allowed = "\n\r\t" if allow_newlines else ""
    if any(ord(char) < 32 and char not in allowed for char in trimmed):
        raise ApiError(400, f"{field} contains characters that are not allowed.")
    return trimmed


def parse_email(value):
    if not isinstance(value, str):
        raise ApiError(400, "Enter a valid email address.")
    email = value.strip().lower()
    if not email or len(email) > 254 or EMAIL_RE.fullmatch(email) is None:
        raise ApiError(400, "Enter a valid email address.")
    return email


def parse_password(value, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str) or len(value) < 8 or len(value) > 72:
        raise ApiError(400, "Password must be 8 to 72 characters.")
    if len(value.encode("utf-8")) > 72:
        raise ApiError(400, "Password must be 72 bytes or fewer.")
    return value


def parse_optional_id(value, label):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > ID_MAX:
        raise ApiError(400, f"{label} must be a positive integer or null.")
    return value


def parse_visibility(value):
    if value not in ("private", "public"):
        raise ApiError(400, "visibility must be private or public.")
    return value


def like_pattern(value):
    if not value:
        return None
    cleaned = "".join(char for char in value if char not in "%_\\")
    if not cleaned:
        return None
    return f"%{cleaned}%"


def parse_page(request):
    page_raw = request.query_params.get("page")
    size_raw = request.query_params.get("page_size")
    if page_raw is None or page_raw == "":
        page = 1
    else:
        page = parse_id(page_raw)
        if page is None:
            raise ApiError(400, "page must be a positive integer.")
        if page > 10000:
            raise ApiError(400, "page is too large.")
    if size_raw is None or size_raw == "":
        page_size = 10
    else:
        page_size = parse_id(size_raw)
        if page_size is None or page_size > 50:
            raise ApiError(400, "page_size must be an integer from 1 to 50.")
    return page, page_size


def parse_sort(request, allowed, default_sort, default_order="desc"):
    sort = request.query_params.get("sort")
    order = request.query_params.get("order")
    if sort is None or sort == "":
        sort = default_sort
    elif sort not in allowed:
        options = ", ".join(allowed)
        raise ApiError(400, f"sort must be one of: {options}.")
    if order is None or order == "":
        order = default_order
    elif order not in ("asc", "desc"):
        raise ApiError(400, "order must be asc or desc.")
    return sort, order


def order_sql(column, order, tie_column):
    direction = "ASC" if order == "asc" else "DESC"
    return f"{column} {direction}, {tie_column} {direction}"


def parse_choice(request, name, choices):
    raw = request.query_params.get(name)
    if raw is None or raw == "":
        return None
    if raw not in choices:
        rendered = " or ".join(choices) if len(choices) < 3 else ", ".join(choices)
        raise ApiError(400, f"{name} must be {rendered}.")
    return raw


def parse_search(request):
    raw = request.query_params.get("q")
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ApiError(400, "q must be 120 characters or fewer.")
    trimmed = raw.strip()
    if not trimmed:
        return None
    if len(trimmed) > 120:
        raise ApiError(400, "q must be 120 characters or fewer.")
    return trimmed


def optional_query_id(request, name, label):
    raw = request.query_params.get(name)
    if raw is None or raw == "":
        return None
    parsed = parse_id(raw)
    if parsed is None:
        raise ApiError(400, f"{label} must be a positive integer.")
    return parsed
