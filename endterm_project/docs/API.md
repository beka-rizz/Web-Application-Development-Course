# Streakline API

Base URL: `http://localhost:3000`

The browser uses the same routes through nginx at `http://localhost:8080/api/...`. OpenAPI for this process is at `/docs`.

Send JSON as `Content-Type: application/json`. Errors are always:

```json
{"error": "Human readable message."}
```

| Status | When |
| --- | --- |
| 400 | Missing or invalid field, including a bad query parameter |
| 401 | Missing, unknown, or expired session. Login uses a different message |
| 403 | The row exists and belongs to someone else |
| 404 | Missing row, or a private habit requested on the public board |
| 405 | Method not allowed |
| 409 | Duplicate email, category name, or check-in date |
| 500 | Unexpected server error: `"Unexpected server error."` |
| 503 | MySQL is down: `"Database unavailable."` |

A missing route returns `404` `"Not found."`. A bad method returns `405` `"Method not allowed."`. A body that is not a JSON object returns `400` `"Request body must be valid JSON."` or `"Request body must be a JSON object."`

## Auth

Sign up and log in return the user and a token, and set the cookie `streakline_session` (`HttpOnly`, `Path=/`, `SameSite=Lax`, 14 days). Protected routes accept that cookie or `Authorization: Bearer <token>`. A bearer token wins over the cookie. The database stores the SHA-256 hash, not the token.

Wrong login is `401` `"Email or password is incorrect."` The check takes the same time when the email is unknown. Any other protected call without a live session is `401` `"Sign in to continue."`

Logout deletes the presented session and clears the cookie. It is `204` when a token was sent, even if that token was already invalid, and `401` when no token was sent.

Changing the password or email requires `current_password`. A wrong current password is `400` `"Current password is incorrect."` Existing sessions stay valid until logout.

Passwords are 8 to 72 characters and at most 72 bytes. Display names are 1 to 60 characters. Emails are stored lowercase.

### `POST /auth/signup` → 201

```json
{"email": "ada@example.com", "password": "paper-ledger-42", "display_name": "Ada"}
```

`409` `"An account with this email already exists."`

### `POST /auth/login` → 200

```json
{"email": "ada@example.com", "password": "paper-ledger-42"}
```

Both responses:

```json
{"user": {"id": 1, "email": "ada@example.com", "display_name": "Ada", "created_at": "2026-12-18 12:00:00"}, "token": "..."}
```

### `POST /auth/logout` → 204

### `GET /auth/me` → 200

Returns the user object. No password hash.

### `PATCH /auth/me` → 200

Send one or more of `display_name`, `email`, `password`. Email and password also need `current_password`. An empty body is `400` `"Provide a field to update."` A taken email is the same `409` as signup.

## Lists

List routes return `page` (default 1), `page_size` (default 10, max 50), `total`, `pages` (`0` when empty), `sort`, and `order`, plus the filters that were applied.

`page` must be a positive integer up to 10000. `page_size` must be 1 to 50. `order` is `asc` or `desc`. `sort` must be one of the names listed on that route. Search `q` is at most 120 characters. `%`, `_`, and `\` are stripped before the `LIKE` match, so they are not wildcards.

`as_of` is `YYYY-MM-DD` from `2000-01-01` through tomorrow UTC. Omitted, it is today UTC. A bad value is `400` `"Date must be YYYY-MM-DD, from 2000-01-01 through tomorrow."` The page sends the browser's local date so a streak follows the person using it.

## Categories

Owned by the signed-in user. Another user's category is `403` `"You do not have permission to view this category."` or `"... change this category."` A missing id is `404` `"Category not found."`

`name` is required, at most 40 characters. `description` is optional, at most 200 characters. Names are unique per user, case-insensitive: `409` `"You already have a category with this name."`

### `GET /categories`

Query: `q` (name or description), `sort` (`name`, `created_at`, `habit_count`; default `name`), `order` (default `asc`), `page`, `page_size`.

```json
{"q": "", "sort": "name", "order": "asc", "page": 1, "page_size": 10, "total": 1, "pages": 1, "categories": []}
```

Each category: `id`, `name`, `description`, `habit_count`, `created_at`, `updated_at`.

### `POST /categories` → 201

```json
{"name": "Reading", "description": "Pages, not hours."}
```

### `GET /categories/{id}`

Same object. `habit_count` is the number of habits currently in the category.

### `PATCH /categories/{id}`

Send `name` and/or `description`. `description: null` clears it. An empty body is `400` `"Provide a field to update."`

### `DELETE /categories/{id}` → 204

Habits stay. Their `category_id` becomes null.

## Habits

Owned by the signed-in user. A missing habit is `404` `"Habit not found."` Someone else's habit is `403` `"You do not have permission to view this habit."` or `"... change this habit."`

`name` is required, at most 120 characters. `description` is optional, at most 500. `visibility` is `private` (default) or `public`; anything else is `400` `"visibility must be private or public."` `category_id` is a positive integer or null. A missing category is `404` `"Category not found."` Another user's category is `403` `"You do not have permission to use this category."`

A habit object also includes `current_streak`, `longest_streak`, `total_checkins`, `last_checkin`, and `checked_in_on` for `as_of`. `category` is `{id, name}` or null.

### `GET /habits`

Query: `q` (name or description), `category_id`, `visibility` (`private` or `public`), `checked` (`yes` if logged on `as_of`, `no` if not), `sort` (`created_at`, `updated_at`, `name`, `current_streak`, `longest_streak`, `total_checkins`; default `created_at` desc), `order`, `page`, `page_size`, `as_of`.

A `category_id` that is not yours is `403` before the list runs.

### `POST /habits` → 201

```json
{"name": "Read 20 pages", "description": "A chapter is enough.", "visibility": "private", "category_id": 4}
```

`as_of` is a query parameter and only affects the streak fields on the returned habit.

### `GET /habits/{id}`

Query: `as_of`.

### `PATCH /habits/{id}`

Send any of `name`, `description`, `visibility`, `category_id`. An empty body is `400` `"Provide a field to update."` Query: `as_of`.

### `DELETE /habits/{id}` → 204

Deletes the habit and its check-ins.

### `GET /habits/{id}/stats`

Query: `as_of`. Returns the habit (no owner), `total_checkins`, `current_streak`, `longest_streak`, `last_checkin`, `checked_in_on`, `streaks`, and `checkins` with notes. Each streak is `{start_date, end_date, length, active}`.

## Check-ins

One per habit per date. A second log for the same date is `409` `"Already checked in on this date."` A missing check-in, or one on a different habit, is `404` `"Check-in not found."` Notes are at most 280 characters.

### `GET /habits/{id}/checkins`

Query: `q` (note), `from`, `to` (inclusive dates), `sort` (`checked_on` or `created_at`; default `checked_on` desc), `order`, `page`, `page_size`. `from` after `to` is `400` `"from must be on or before to."`

### `POST /habits/{id}/checkins` → 201

```json
{"checked_on": "2026-12-18", "note": "Finished the chapter."}
```

`checked_on` defaults to today UTC. The date must be in the same range as `as_of`.

### `PATCH /habits/{id}/checkins/{checkin_id}`

Send `note` and/or `checked_on`. Neither is `400` `"Provide note or checked_on to update."` `note: null` clears the note. Moving onto a date that already has a check-in is `409`.

### `DELETE /habits/{id}/checkins/{checkin_id}` → 204

Removing a day changes the streak on the next stats read.

## Public board

No session required. A valid session adds `owned: true` when the viewer is the owner. Private and missing habits are both `404` `"Habit not found."` so a private id is not distinguishable from a missing one.

Public habit objects add `owner.display_name` and `owned`. They do not include the owner's user id. Check-ins on this board are `{checked_on}` only.

### `GET /public/habits`

Query: `q` (habit name, description, or owner display name), `sort` (`current_streak`, `longest_streak`, `total_checkins`, `name`, `created_at`; default `current_streak` desc), `order`, `page`, `page_size`, `as_of`.

### `GET /public/habits/{id}`

Query: `as_of`. Same shape as `/habits/{id}/stats`, plus `owner` and `owned`, with notes removed from `checkins`.

## Summary

### `GET /summary`

Signed in. Query: `as_of`.

```json
{
  "as_of": "2026-12-18",
  "habit_count": 2,
  "logged_today": 1,
  "still_open": 1,
  "active_streaks": 1,
  "best_current_streak": 3,
  "best_longest_streak": 3,
  "public_count": 1
}
```

`logged_today` and `still_open` use `as_of`. `active_streaks` counts habits whose current streak is above 0.

## Streaks

Check-in dates are grouped into runs of consecutive days. The current streak is the length of the run whose last day is `as_of` or the day before. Any other run has current length 0. The longest streak is the longest run in the whole history. Deleting a check-in splits or shortens the run, and the next read uses the dates that remain.

## Health

### `GET /health` → 200

```json
{"status": "ok", "database": "up"}
```

Used by the backend container health check.
