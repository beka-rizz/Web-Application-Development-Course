from sqlalchemy import text

from app.serialize import as_date, as_int, as_timestamp, checkin_json, public_checkin_json
from app.validate import like_pattern

# Consecutive dates share a key: days since 2000-01-01 minus the row number.
# A missed day changes that key, so each group is one streak.
HABIT_CTE = """
WITH dated AS (
  SELECT
    habit_id,
    checked_on,
    DATEDIFF(checked_on, '2000-01-01')
      - ROW_NUMBER() OVER (PARTITION BY habit_id ORDER BY checked_on) AS streak_key
  FROM checkins
),
streaks AS (
  SELECT
    habit_id,
    MIN(checked_on) AS start_date,
    MAX(checked_on) AS end_date,
    COUNT(*) AS length
  FROM dated
  GROUP BY habit_id, streak_key
),
summary AS (
  SELECT
    habit_id,
    MAX(length) AS longest_streak,
    MAX(
      CASE
        WHEN end_date >= DATE_SUB(:as_of, INTERVAL 1 DAY) THEN length
        ELSE 0
      END
    ) AS current_streak,
    MAX(end_date) AS last_checkin,
    SUM(length) AS total_checkins
  FROM streaks
  GROUP BY habit_id
)
"""

HABIT_COLUMNS = """
SELECT
  h.id,
  h.user_id,
  h.category_id,
  h.name,
  h.description,
  h.visibility,
  h.created_at,
  h.updated_at,
  u.display_name AS owner_name,
  c.name AS category_name,
  COALESCE(s.longest_streak, 0) AS longest_streak,
  COALESCE(s.current_streak, 0) AS current_streak,
  s.last_checkin,
  COALESCE(s.total_checkins, 0) AS total_checkins,
  IF(ci.habit_id IS NULL, 0, 1) AS checked_in_on
"""

HABIT_FROM = """
FROM habits h
JOIN users u ON u.id = h.user_id
LEFT JOIN categories c ON c.id = h.category_id
LEFT JOIN summary s ON s.habit_id = h.id
LEFT JOIN (
  SELECT habit_id
  FROM checkins
  WHERE checked_on = :as_of
) ci ON ci.habit_id = h.id
"""

COUNT_FROM = """
FROM habits h
JOIN users u ON u.id = h.user_id
LEFT JOIN (
  SELECT habit_id
  FROM checkins
  WHERE checked_on = :as_of
) ci ON ci.habit_id = h.id
"""

HABIT_SORTS = {
    "created_at": "h.created_at",
    "updated_at": "h.updated_at",
    "name": "h.name",
    "current_streak": "current_streak",
    "longest_streak": "longest_streak",
    "total_checkins": "total_checkins",
}

PUBLIC_SORTS = {
    "current_streak": "current_streak",
    "longest_streak": "longest_streak",
    "total_checkins": "total_checkins",
    "name": "h.name",
    "created_at": "h.created_at",
}


async def fetch_all(session, sql, params):
    result = await session.execute(text(sql), params)
    return result.mappings().all()


async def fetch_one(session, sql, params):
    rows = await fetch_all(session, sql, params)
    return rows[0] if rows else None


def habit_where(*, user_id=None, public=False, q=None, category_id=None, visibility=None, checked=None, search_owner=False):
    clauses = []
    params = {}
    if public:
        clauses.append("h.visibility = 'public'")
    if user_id is not None:
        clauses.append("h.user_id = :user_id")
        params["user_id"] = user_id
    pattern = like_pattern(q) if q else None
    if pattern:
        if search_owner:
            clauses.append(
                "(h.name LIKE :like OR COALESCE(h.description, '') LIKE :like OR u.display_name LIKE :like)"
            )
        else:
            clauses.append("(h.name LIKE :like OR COALESCE(h.description, '') LIKE :like)")
        params["like"] = pattern
    if category_id is not None:
        clauses.append("h.category_id = :category_id")
        params["category_id"] = category_id
    if visibility is not None:
        clauses.append("h.visibility = :visibility")
        params["visibility"] = visibility
    if checked == "yes":
        clauses.append("ci.habit_id IS NOT NULL")
    elif checked == "no":
        clauses.append("ci.habit_id IS NULL")
    return " AND ".join(clauses), params


async def list_habit_rows(session, *, as_of, where, params, order_by, page, page_size):
    bind = {**params, "as_of": as_of}
    total_row = await fetch_one(session, f"SELECT COUNT(*) AS total {COUNT_FROM} WHERE {where}", bind)
    total = as_int(total_row["total"]) if total_row else 0
    rows = await fetch_all(
        session,
        f"""
        {HABIT_CTE}
        {HABIT_COLUMNS}
        {HABIT_FROM}
        WHERE {where}
        ORDER BY {order_by}
        LIMIT :limit OFFSET :offset
        """,
        {**bind, "limit": page_size, "offset": (page - 1) * page_size},
    )
    return rows, total


async def habit_row(session, habit_id, as_of):
    return await fetch_one(
        session,
        f"""
        {HABIT_CTE}
        {HABIT_COLUMNS}
        {HABIT_FROM}
        WHERE h.id = :habit_id
        """,
        {"habit_id": habit_id, "as_of": as_of},
    )


async def summarize_user(session, user_id, as_of):
    row = await fetch_one(
        session,
        f"""
        {HABIT_CTE}
        SELECT
          COUNT(*) AS habit_count,
          COALESCE(SUM(checked_in_on), 0) AS logged_today,
          COALESCE(SUM(CASE WHEN checked_in_on = 0 THEN 1 ELSE 0 END), 0) AS still_open,
          COALESCE(SUM(CASE WHEN current_streak > 0 THEN 1 ELSE 0 END), 0) AS active_streaks,
          COALESCE(MAX(current_streak), 0) AS best_current_streak,
          COALESCE(MAX(longest_streak), 0) AS best_longest_streak,
          COALESCE(SUM(CASE WHEN visibility = 'public' THEN 1 ELSE 0 END), 0) AS public_count
        FROM (
          {HABIT_COLUMNS}
          {HABIT_FROM}
          WHERE h.user_id = :user_id
        ) owned
        """,
        {"user_id": user_id, "as_of": as_of},
    )
    row = row or {}
    return {
        "as_of": as_of,
        "habit_count": as_int(row.get("habit_count")),
        "logged_today": as_int(row.get("logged_today")),
        "still_open": as_int(row.get("still_open")),
        "active_streaks": as_int(row.get("active_streaks")),
        "best_current_streak": as_int(row.get("best_current_streak")),
        "best_longest_streak": as_int(row.get("best_longest_streak")),
        "public_count": as_int(row.get("public_count")),
    }


async def habit_stats(session, habit_id, as_of, *, hide_notes=False):
    header = await fetch_one(
        session,
        """
        SELECT
          h.id,
          h.name,
          h.description,
          h.visibility,
          h.created_at,
          h.updated_at,
          h.category_id,
          c.name AS category_name,
          u.display_name AS owner_name
        FROM habits h
        JOIN users u ON u.id = h.user_id
        LEFT JOIN categories c ON c.id = h.category_id
        WHERE h.id = :habit_id
        """,
        {"habit_id": habit_id},
    )
    if header is None:
        return None

    summary = await fetch_one(
        session,
        """
        WITH dated AS (
          SELECT
            checked_on,
            DATEDIFF(checked_on, '2000-01-01')
              - ROW_NUMBER() OVER (ORDER BY checked_on) AS streak_key
          FROM checkins
          WHERE habit_id = :habit_id
        ),
        streaks AS (
          SELECT
            MIN(checked_on) AS start_date,
            MAX(checked_on) AS end_date,
            COUNT(*) AS length
          FROM dated
          GROUP BY streak_key
        )
        SELECT
          COALESCE(MAX(length), 0) AS longest_streak,
          COALESCE(
            MAX(
              CASE
                WHEN end_date >= DATE_SUB(:as_of, INTERVAL 1 DAY) THEN length
                ELSE 0
              END
            ),
            0
          ) AS current_streak,
          MAX(end_date) AS last_checkin,
          COALESCE(SUM(length), 0) AS total_checkins
        FROM streaks
        """,
        {"habit_id": habit_id, "as_of": as_of},
    )
    runs = await fetch_all(
        session,
        """
        WITH dated AS (
          SELECT
            checked_on,
            DATEDIFF(checked_on, '2000-01-01')
              - ROW_NUMBER() OVER (ORDER BY checked_on) AS streak_key
          FROM checkins
          WHERE habit_id = :habit_id
        ),
        streaks AS (
          SELECT
            MIN(checked_on) AS start_date,
            MAX(checked_on) AS end_date,
            COUNT(*) AS length
          FROM dated
          GROUP BY streak_key
        )
        SELECT
          start_date,
          end_date,
          length,
          end_date >= DATE_SUB(:as_of, INTERVAL 1 DAY) AS active
        FROM streaks
        ORDER BY start_date DESC
        """,
        {"habit_id": habit_id, "as_of": as_of},
    )
    checkin_rows = await fetch_all(
        session,
        """
        SELECT id, habit_id, checked_on, note
        FROM checkins
        WHERE habit_id = :habit_id
        ORDER BY checked_on DESC, id DESC
        """,
        {"habit_id": habit_id},
    )
    summary = summary or {}
    category = None
    if header["category_id"] is not None:
        category = {"id": header["category_id"], "name": header["category_name"]}
    checkins = [public_checkin_json(row) if hide_notes else checkin_json(row, include_note=True) for row in checkin_rows]
    return {
        "habit": {
            "id": header["id"],
            "name": header["name"],
            "description": header["description"],
            "visibility": header["visibility"],
            "category": category,
            "created_at": as_timestamp(header["created_at"]),
            "updated_at": as_timestamp(header["updated_at"]),
        },
        "owner": {"display_name": header["owner_name"]},
        "as_of": as_of,
        "total_checkins": as_int(summary.get("total_checkins")),
        "current_streak": as_int(summary.get("current_streak")),
        "longest_streak": as_int(summary.get("longest_streak")),
        "last_checkin": as_date(summary.get("last_checkin")),
        "checked_in_on": any(as_date(row["checked_on"]) == as_of for row in checkin_rows),
        "streaks": [
            {
                "start_date": as_date(row["start_date"]),
                "end_date": as_date(row["end_date"]),
                "length": as_int(row["length"]),
                "active": bool(as_int(row["active"])),
            }
            for row in runs
        ],
        "checkins": checkins,
    }


async def list_checkin_rows(session, habit_id, *, where, params, order_by, page, page_size):
    bind = {"habit_id": habit_id, **params}
    total_row = await fetch_one(
        session,
        f"SELECT COUNT(*) AS total FROM checkins WHERE {where}",
        bind,
    )
    rows = await fetch_all(
        session,
        f"""
        SELECT id, habit_id, checked_on, note, created_at, updated_at
        FROM checkins
        WHERE {where}
        ORDER BY {order_by}
        LIMIT :limit OFFSET :offset
        """,
        {**bind, "limit": page_size, "offset": (page - 1) * page_size},
    )
    return rows, as_int(total_row["total"]) if total_row else 0
