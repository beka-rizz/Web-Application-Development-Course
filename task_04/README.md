# Attendance

An attendance board for courses, class sessions, and the students on each roll. It extends the task 03 API with accounts, a one-to-one profile, full create/read/update/delete, JWT authentication, a React client, and three Docker services.

| Service | What it runs | Address |
| --- | --- | --- |
| `frontend` | React, served by nginx | http://localhost:8080 |
| `backend` | FastAPI | http://localhost:3000 |
| `db` | PostgreSQL 16 | internal only, host name `db` |

The page and Postman both talk to FastAPI. nginx on the frontend proxies `/api/` to the backend container, so the browser stays on one origin. PostgreSQL is not published on the host.

```mermaid
flowchart LR
  browser[Browser] --> frontend[frontend :8080]
  postman[Postman] --> backend[backend :3000]
  frontend -->|/api| backend
  backend --> db[(PostgreSQL)]
```

## Run

Install [Docker](https://docs.docker.com/get-docker/) with Compose. From this folder:

```bash
docker compose up --build
```

The defaults in `docker-compose.yml` are enough for local coursework. To change them, copy the example and edit it first. Compose reads `.env` automatically. Do not commit `.env`.

```bash
cp .env.example .env
```

When the containers are healthy:

- UI: http://localhost:8080
- API: http://localhost:3000
- Interactive docs: http://localhost:3000/docs

The first start creates the tables and loads the seed. Later starts keep the data in the `attendance_data` volume.

Stop with `Ctrl+C`, or from another terminal:

```bash
docker compose down
```

`docker compose down` keeps the database. To drop it and load the seed again:

```bash
docker compose down -v
docker compose up --build
```

To wipe and reseed without deleting the volume:

```bash
docker compose exec backend python -m app.seed
```

That command drops every table and inserts the seed again.

### Seeded sign-in

Every seeded account uses the password `demo12345`. Use **demo** in the UI.

| Username | Name |
| --- | --- |
| `demo` | Dana Idrissova |
| `nurgul` | Nurgul Aman |
| `serik` | Serik Bolat |
| `alina` | Alina Cho |
| `damir` | Damir Yess |
| `zhanar` | Zhanar Nur |
| `olzhas` | Olzhas Kai |
| `marat` | Marat Ulan |
| `aina` | Aina Turs |
| `ruslan` | Ruslan Bek |

These accounts are instructors. Students on a roll do not have logins.

Try the API directly:

```bash
curl -s http://localhost:3000/api/courses

curl -s -X POST http://localhost:3000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo","password":"demo12345"}'

curl -s http://localhost:3000/api/students \
  -H "Authorization: Bearer TOKEN"
```

Replace `TOKEN` with the `token` field from login.

## Relationships

```mermaid
erDiagram
  User ||--|| Profile : has
  Course ||--o{ Student : enrolls
  Course ||--o{ Session : schedules
  Student ||--o{ Attendance : receives
  Session ||--o{ Attendance : records
```

| Relationship | Kind | Meaning |
| --- | --- | --- |
| User — Profile | one-to-one | `profiles.user_id` is unique and required. A user has at most one profile. Signup creates both rows. Deleting the user deletes the profile. |
| Course — Student | one-to-many | A course has many students. A student belongs to one course. |
| Course — Session | one-to-many | A course has many class sessions. A session belongs to one course. |
| Student — Session | many-to-many | Attendance is the join. A student can be marked in many sessions, and a session can include many students. The pair is unique. The row stores `status` (`PRESENT`, `ABSENT`, `LATE`) and an optional note. |

Deleting a course deletes its students, sessions, and attendance rows. Deleting a student or a session deletes the attendance rows that point at it.

The seed inserts 10 users, 10 profiles, 10 courses, 12 students, 12 sessions, and 17 attendance rows. Every table has at least 10 records. Web Development (`WEB301`) is the course with several students and sessions. On the session "JSON Web Tokens", Arman Bek has no mark yet.

## JWT authentication

Signup and login check the password with bcrypt and return a signed token. The password hash stays in PostgreSQL. The token is not stored on the server.

The token is a JSON Web Token with three parts: header, payload, and signature, separated by dots. This API signs it with HMAC-SHA256 (`HS256`) and the server secret `JWT_SECRET`.

The payload carries three claims:

| Claim | Meaning |
| --- | --- |
| `sub` | The user id, as a string. This is what the server trusts. |
| `username` | The username at the time the token was issued. The server does not authorize from this claim. It loads the user from the database by `sub`, so a renamed account keeps working. |
| `exp` | Expiry time. The default lifetime is 1440 minutes (24 hours), from `JWT_EXPIRES_MINUTES`. |

The client sends the token on later requests:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

On a protected route the server checks, in order:

1. The header is present and uses the Bearer scheme. If not, `401` with `"Authentication required"`.
2. The signature matches `JWT_SECRET`, the algorithm is HS256, and `exp` and `sub` are present. A bad signature is `401` `"Invalid token"`. A past `exp` is `401` `"Token has expired"`.
3. A user with that id still exists. If the account is gone, `401` `"User not found"`.

Two limits are worth knowing. Logout only deletes the token in the browser. A copied token still works until it expires. Changing the password does not invalidate tokens that were already issued, because the password is not part of the signature. Both are acceptable here because the API is stateless and this deployment is local HTTP. A production service would send the site over HTTPS and would keep a revocation list or a short lifetime plus a refresh token.

`POST /api/auth/signup` and `POST /api/auth/login` are public. They are the calls that create the token, so they cannot require one. Every other `POST`, `PUT`, `PATCH`, and `DELETE` requires the header above.

## Protected API endpoints

Reads of the course catalog are public. Everything else requires a token, including reads of students, sessions, attendance, and profiles. There are no filter or query parameters. List routes return every row.

| Access | Methods and paths |
| --- | --- |
| Public | `GET /`, `GET /api/health`, `GET /api/courses`, `GET /api/courses/{id}` |
| Public, because they issue the token | `POST /api/auth/signup`, `POST /api/auth/login` |
| Token required | `GET /api/auth/me`, `PATCH /api/auth/me`, `PATCH /api/auth/me/password` |
| Token required | All of `/api/students`, `/api/sessions`, `/api/attendances`, `/api/profiles` |
| Token required | `POST`, `PUT`, `PATCH`, `DELETE /api/courses`, and the nested course routes |

In the `/docs` page, click **Authorize** and paste the token only, without the word `Bearer`.

### Auth

#### `POST /api/auth/signup`

Body: `username` (3–30, letters, numbers, underscores, stored lowercase), `email`, `password` (8–72 characters), optional `fullName`.

Response `201`:

```json
{
  "token": "eyJ...",
  "user": {
    "id": 11,
    "username": "dana",
    "email": "dana@kbtu.kz",
    "createdAt": "2026-11-30T12:00:00.000Z",
    "updatedAt": "2026-11-30T12:00:00.000Z",
    "profile": { "id": 11, "fullName": "dana", "phone": null, "bio": null }
  }
}
```

`409` if the username or email is taken. Omitted `fullName` is stored as the username.

#### `POST /api/auth/login`

Body: `username`, `password`. Response `200` has the same shape as signup. `401` `"Invalid username or password"` covers an unknown user and a wrong password.

#### `GET /api/auth/me`

The signed-in user, including the profile. Requires a token.

#### `PATCH /api/auth/me`

Body: `{ "username": "new_name" }`. Response `200` is the user. `409` if another account has that name.

#### `PATCH /api/auth/me/password`

Body: `currentPassword`, `newPassword`. Response `200`: `{ "message": "Password updated" }`. `400` if the current password is wrong, or if the new password is the same as the current one. The existing token stays valid.

### Courses

| Method | Path | Auth | Body |
| --- | --- | --- | --- |
| `GET` | `/api/courses` | no | List. Each item includes `_count.students` and `_count.sessions`. |
| `GET` | `/api/courses/{id}` | no | One course, with the same counts. |
| `POST` | `/api/courses` | yes | `name`, `code`, optional `description`. `201` returns the course. |
| `PUT` | `/api/courses/{id}` | yes | Replaces `name`, `code`, and `description`. Omitted `description` becomes `null`. |
| `PATCH` | `/api/courses/{id}` | yes | Any of those fields. At least one is required. |
| `DELETE` | `/api/courses/{id}` | yes | `204` and an empty body. Cascades to students, sessions, and attendance. |
| `GET` | `/api/courses/{id}/students` | yes | Students in that course. |
| `POST` | `/api/courses/{id}/students` | yes | `firstName`, `lastName`, `email`, `studentNumber`. |
| `GET` | `/api/courses/{id}/sessions` | yes | Sessions, earliest date first, with an attendance count. |
| `POST` | `/api/courses/{id}/sessions` | yes | `topic`, `date` (`2026-12-02` or an ISO datetime). |

`code` is stored uppercase and may contain letters, numbers, and hyphens. `409` if another course already uses it.

### Students

| Method | Path | Body |
| --- | --- | --- |
| `GET` | `/api/students` | |
| `POST` | `/api/students` | `firstName`, `lastName`, `email`, `studentNumber`, `courseId` |
| `GET` | `/api/students/{id}` | Includes the course id, name, and code. |
| `PUT` | `/api/students/{id}` | Same fields as create. |
| `PATCH` | `/api/students/{id}` | Any of those fields. At least one. |
| `DELETE` | `/api/students/{id}` | Also deletes that student's attendance. |
| `GET` | `/api/students/{id}/attendances` | Attendance rows, with the session summary. |

All of these require a token. Email is stored lowercase. Student numbers are stored uppercase. `409` if the email or student number belongs to someone else. Moving a student to another course is rejected with `400` while that student still has attendance rows.

### Sessions

| Method | Path | Body |
| --- | --- | --- |
| `GET` | `/api/sessions` | Includes the course summary and an attendance count. |
| `POST` | `/api/sessions` | `topic`, `date`, `courseId` |
| `GET` | `/api/sessions/{id}` | |
| `PUT` | `/api/sessions/{id}` | `topic`, `date`, `courseId` |
| `PATCH` | `/api/sessions/{id}` | Any of those fields. At least one. |
| `DELETE` | `/api/sessions/{id}` | Also deletes that session's attendance. |
| `GET` | `/api/sessions/{id}/attendances` | Rows, with the student summary. |
| `POST` | `/api/sessions/{id}/attendances` | `studentId`, `status`, optional `note` |

All require a token. The student must belong to the session's course. One attendance row per student per session: a second insert is `409`. Changing a session's course is rejected with `400` while it still has attendance rows.

### Attendances

| Method | Path | Body |
| --- | --- | --- |
| `GET` | `/api/attendances` | |
| `POST` | `/api/attendances` | `studentId`, `sessionId`, `status`, optional `note` |
| `GET` | `/api/attendances/{id}` | |
| `PUT` | `/api/attendances/{id}` | Replaces `status` and `note`. Omitted `note` becomes `null`. The student and session stay as they are. |
| `PATCH` | `/api/attendances/{id}` | `status` and/or `note`. `note: null` clears the note. |
| `DELETE` | `/api/attendances/{id}` | |

All require a token. `status` is `PRESENT`, `ABSENT`, or `LATE`. Responses include a short student summary and a short session summary.

### Profiles

The one-to-one row for an account. All require a token. `userId` is set on create and cannot be changed afterwards.

| Method | Path | Body |
| --- | --- | --- |
| `GET` | `/api/profiles` | |
| `POST` | `/api/profiles` | `userId`, `fullName`, optional `phone`, optional `bio` |
| `GET` | `/api/profiles/{id}` | Includes the username and email. |
| `PUT` | `/api/profiles/{id}` | Replaces `fullName`, `phone`, and `bio`. |
| `PATCH` | `/api/profiles/{id}` | Any of those fields. At least one. |
| `DELETE` | `/api/profiles/{id}` | The user account remains. |

`409` `"This user already has a profile"` if that user already has a row. `404` if the user id does not exist.

## Errors

| Status | When |
| --- | --- |
| 400 | Body or URL id fails validation, JSON is invalid, the student is not in the session's course, or the current password is wrong |
| 401 | Missing token, invalid token, expired token, or wrong login |
| 404 | The row or route does not exist |
| 409 | Duplicate username, email, course code, student number, profile, or attendance pair |
| 500 | Unexpected server error |

Validation errors:

```json
{
  "error": "Validation failed",
  "details": [{ "field": "body.email", "message": "Invalid email" }]
}
```

Other errors:

```json
{ "error": "Course not found" }
```

`DELETE` responses have an empty body. There is no `422`. Validation is returned as `400`.

## Frontend

The client is React with React Router, built by Vite. nginx serves the compiled files and forwards `/api/...` to the backend without stripping the prefix, because the FastAPI routes include `/api`.

| File | Role |
| --- | --- |
| `frontend/src/api.js` | `fetch` wrapper. Adds `Authorization: Bearer` when a token is stored. Turns a non-OK response into an error that carries `status` and `details`. A `401` on a call that sent a token clears the session, except for login and signup, where `401` means the password was wrong. |
| `frontend/src/auth.jsx` | Holds the current user. On load, if `localStorage` has `attendance_token`, it calls `GET /api/auth/me`. |
| `frontend/src/components/ProtectedRoute.jsx` | Gate for `/profile` and `/attendance`. |
| `frontend/src/pages/Catalog.jsx` | Public course list from `GET /api/courses`. |
| `frontend/src/pages/Login.jsx` and `Signup.jsx` | Store the token from the response. |
| `frontend/src/pages/Profile.jsx` | Shows the current user, changes the username, changes the password, and edits the one profile. |
| `frontend/src/pages/Attendance.jsx` | The signed-in roll: choose a course and session, mark, update, or remove attendance, add a session, delete a session. |

The token lives in `localStorage` under `attendance_token`. Each protected call reads it and sets the header. The page handles three states you can see:

- Loading. The catalog says "Loading courses…". A protected page says "Checking your session…" until `/api/auth/me` returns. Buttons say "Saving…" or "Signing in…" and are disabled while the request is in flight.
- Errors. The message from `error`, plus any `details`, is shown in a banner. A wrong password, a taken username, and a validation failure all stay on the page. A network failure says "Could not reach the API."
- The token. Login and signup save it. Logout removes it. A `401` from a protected call removes it and the route guard sends you to login.

The meaningful signed-in feature is the roll, not a second copy of the catalog. It calls:

- `GET /api/courses/{id}/students` and `GET /api/courses/{id}/sessions`
- `GET /api/sessions/{id}/attendances`
- `POST /api/attendances` to mark a student
- `PATCH /api/attendances/{id}` to change status or note
- `DELETE /api/attendances/{id}` to clear a mark
- `POST /api/sessions` and `DELETE /api/sessions/{id}` to add or remove a session

Profile calls `GET /api/auth/me`, `PATCH /api/auth/me`, `PATCH /api/auth/me/password`, and `PATCH /api/profiles/{id}`.

## Route protection

`/profile` and `/attendance` are wrapped in `ProtectedRoute`. The check is:

1. Wait until the startup `GET /api/auth/me` finishes. Show "Checking your session…" so a refresh does not flash the login page.
2. If that call failed because the API is down, show the error and a retry. The token is kept.
3. If there is no user, redirect to `/login` and remember the path in router state. After a successful login, the app returns there. Opening the roll from a course card also carries the course id.
4. If there is a user, render the page.

That guard is a routing rule in the browser. It is not the security boundary. The compiled JavaScript still contains the page components, and anyone can call the API with curl. The boundary is the token check on the server. A logged-out visitor can load the course catalog, because that `GET` is public. The same visitor who opens `/attendance` or `/profile` is sent to login, and a `POST` or `PATCH` without a token receives `401` even if the request never came from this UI.

Login and signup redirect away when a user is already signed in, so those forms are not shown on top of an active session.

## Postman

Import `postman/Attendance_API.postman_collection.json`. The collection variable `baseUrl` is `http://localhost:3000`.

Run the collection from top to bottom with the Collection Runner. The demo login stores a token, then signup replaces it with a throwaway user so the demo password is not changed. Requests after that inherit Bearer `{{token}}`. Requests that must be anonymous set auth to no-auth, including the public course list and the `401` checks. Later requests reuse ids saved by earlier ones. Unique course codes, usernames, and emails use Postman's `{{$timestamp}}`.

## Configuration

| Variable | Default | Used for |
| --- | --- | --- |
| `POSTGRES_USER` | `attendance` | Database user |
| `POSTGRES_PASSWORD` | `attendance` | Database password |
| `POSTGRES_DB` | `attendance` | Database name |
| `JWT_SECRET` | `dev-only-change-me` | HMAC secret for tokens. Change this if the machine is shared. |
| `JWT_EXPIRES_MINUTES` | `1440` | Token lifetime |
| `BACKEND_PORT` | `3000` | Host port for FastAPI |
| `FRONTEND_PORT` | `8080` | Host port for the page |

Inside Compose, the API connects to host `db` on port `5432`. Passwords are passed to SQLAlchemy as connection fields, not pasted into a URL, so characters such as `@` are safe. The seed password is for this local dataset only.
