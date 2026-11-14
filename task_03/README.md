# Attendance API

REST API for an attendance management system. A course has many students and many sessions. Each attendance record marks one student for one session.

Stack: Python, FastAPI, SQLAlchemy, SQLite.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed.py
python main.py
```

The API listens on `http://localhost:3000`.

The database file is `attendance.db`. `python seed.py` reloads two courses, two students, one session, and two attendance records.

Import `postman/Attendance_API.postman_collection.json` into Postman and run the collection from top to bottom with the Collection Runner. Each request stores the ids the later requests need. Unique course codes, emails, and student numbers use Postman's `{{$timestamp}}`, so the collection can be run again.

## Models

| Model | Fields | Relationships |
| --- | --- | --- |
| Course | `name`, `code` (unique), `description` | one-to-many Students, one-to-many Sessions |
| Student | `firstName`, `lastName`, `email` (unique), `studentNumber` (unique) | many-to-one Course, one-to-many Attendances |
| Session | `topic`, `date` | many-to-one Course, one-to-many Attendances |
| Attendance | `status` (`PRESENT`, `ABSENT`, `LATE`), `note` | many-to-one Student, many-to-one Session. One record per student per session |

Deleting a course deletes its students, sessions, and attendance records. Deleting a student or a session deletes the attendance records that belong to it.

## Errors

| Status | When |
| --- | --- |
| 400 | Body or URL id fails validation, JSON is invalid, or the student is not in the session's course |
| 404 | Course, student, session, attendance, or route does not exist |
| 409 | Duplicate course code, email, student number, or attendance for the same student and session |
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

`DELETE` responses have an empty body.

## Endpoints

### Courses

#### `GET /api/courses`

List courses, each with a count of students and sessions.

Response `200`:

```json
[
  {
    "id": 1,
    "name": "Web Development",
    "code": "WEB301",
    "description": "HTTP, REST, and relational data",
    "createdAt": "2026-11-14T08:00:00.000Z",
    "updatedAt": "2026-11-14T08:00:00.000Z",
    "_count": { "students": 2, "sessions": 1 }
  }
]
```

#### `POST /api/courses`

Create a course.

Body:

| Field | Rules |
| --- | --- |
| `name` | required string, 1–120 characters |
| `code` | required string, 2–20 characters, letters, numbers, hyphens, unique |
| `description` | optional string, up to 500 characters, or `null` |

```json
{
  "name": "Databases",
  "code": "DB201",
  "description": "Relational modeling and SQL"
}
```

Response `201`: the created course. `409` if `code` is already used.

#### `GET /api/courses/:id`

Get one course with student and session counts.

Response `200`: one course object, same shape as a list item. `404` if the id does not exist. `400` if `id` is not a positive integer.

#### `PUT /api/courses/:id`

Replace `name`, `code`, and `description`. Omitted `description` is stored as `null`.

Body: same fields and rules as `POST /api/courses`.

Response `200`: the updated course. `404` if the course does not exist. `409` if another course already uses `code`.

#### `DELETE /api/courses/:id`

Delete a course and its students, sessions, and attendance records.

Response `204` with an empty body. `404` if the course does not exist.

#### `GET /api/courses/:id/students`

List students enrolled in the course.

Response `200`:

```json
[
  {
    "id": 1,
    "firstName": "Aida",
    "lastName": "Serik",
    "email": "aida.serik@kbtu.kz",
    "studentNumber": "21B001",
    "courseId": 1,
    "createdAt": "2026-11-14T08:00:00.000Z",
    "updatedAt": "2026-11-14T08:00:00.000Z"
  }
]
```

`404` if the course does not exist.

#### `POST /api/courses/:id/students`

Enroll a student in the course.

Body:

| Field | Rules |
| --- | --- |
| `firstName` | required string, 1–50 characters |
| `lastName` | required string, 1–50 characters |
| `email` | required email, unique, up to 120 characters |
| `studentNumber` | required string, 1–20 characters, unique |

```json
{
  "firstName": "Arman",
  "lastName": "Bek",
  "email": "arman.bek@kbtu.kz",
  "studentNumber": "21B010"
}
```

Response `201`: the created student. `404` if the course does not exist. `409` if the email or student number is already used.

#### `GET /api/courses/:id/sessions`

List sessions of the course, earliest date first. Each session includes an attendance count.

Response `200`:

```json
[
  {
    "id": 1,
    "topic": "REST APIs",
    "date": "2026-11-10T09:00:00.000Z",
    "courseId": 1,
    "createdAt": "2026-11-14T08:00:00.000Z",
    "updatedAt": "2026-11-14T08:00:00.000Z",
    "_count": { "attendances": 2 }
  }
]
```

`404` if the course does not exist.

#### `POST /api/courses/:id/sessions`

Add a class session to the course.

Body:

| Field | Rules |
| --- | --- |
| `topic` | required string, 1–200 characters |
| `date` | required date (`2026-11-14` or an ISO datetime) |

```json
{
  "topic": "SQL joins",
  "date": "2026-11-14T10:00:00.000Z"
}
```

Response `201`: the created session. `404` if the course does not exist.

### Students

#### `GET /api/students/:id`

Get one student, including the course id, name, and code.

Response `200`:

```json
{
  "id": 1,
  "firstName": "Aida",
  "lastName": "Serik",
  "email": "aida.serik@kbtu.kz",
  "studentNumber": "21B001",
  "courseId": 1,
  "createdAt": "2026-11-14T08:00:00.000Z",
  "updatedAt": "2026-11-14T08:00:00.000Z",
  "course": { "id": 1, "name": "Web Development", "code": "WEB301" }
}
```

`404` if the student does not exist.

#### `PATCH /api/students/:id`

Update any of `firstName`, `lastName`, `email`, `studentNumber`. At least one field is required. Field rules match student creation.

```json
{ "firstName": "Amina" }
```

Response `200`: the updated student. `404` if the student does not exist. `409` if the email or student number belongs to someone else.

#### `DELETE /api/students/:id`

Delete a student and that student's attendance records.

Response `204`. `404` if the student does not exist.

#### `GET /api/students/:id/attendances`

List attendance records for the student. Each record includes the session id, topic, date, and course id.

Response `200`:

```json
[
  {
    "id": 1,
    "status": "PRESENT",
    "note": null,
    "studentId": 1,
    "sessionId": 1,
    "createdAt": "2026-11-14T08:00:00.000Z",
    "updatedAt": "2026-11-14T08:00:00.000Z",
    "session": {
      "id": 1,
      "topic": "REST APIs",
      "date": "2026-11-10T09:00:00.000Z",
      "courseId": 1
    }
  }
]
```

`404` if the student does not exist.

### Sessions

#### `GET /api/sessions/:id`

Get one session, including the course summary and an attendance count.

Response `200`:

```json
{
  "id": 1,
  "topic": "REST APIs",
  "date": "2026-11-10T09:00:00.000Z",
  "courseId": 1,
  "createdAt": "2026-11-14T08:00:00.000Z",
  "updatedAt": "2026-11-14T08:00:00.000Z",
  "course": { "id": 1, "name": "Web Development", "code": "WEB301" },
  "_count": { "attendances": 2 }
}
```

`404` if the session does not exist.

#### `DELETE /api/sessions/:id`

Delete a session and its attendance records.

Response `204`. `404` if the session does not exist.

#### `GET /api/sessions/:id/attendances`

List attendance for the session. Each record includes the student's id, name, and student number.

Response `200`:

```json
[
  {
    "id": 1,
    "status": "PRESENT",
    "note": null,
    "studentId": 1,
    "sessionId": 1,
    "createdAt": "2026-11-14T08:00:00.000Z",
    "updatedAt": "2026-11-14T08:00:00.000Z",
    "student": {
      "id": 1,
      "firstName": "Aida",
      "lastName": "Serik",
      "studentNumber": "21B001"
    }
  }
]
```

`404` if the session does not exist.

#### `POST /api/sessions/:id/attendances`

Mark a student for this session. The student must belong to the same course. A student can have only one attendance record per session.

Body:

| Field | Rules |
| --- | --- |
| `studentId` | required positive integer |
| `status` | required, one of `PRESENT`, `ABSENT`, `LATE` |
| `note` | optional string, up to 300 characters, or `null` |

```json
{
  "studentId": 1,
  "status": "LATE",
  "note": "Arrived 10 minutes late"
}
```

Response `201`: the created attendance record, including the student summary. `404` if the session or student does not exist. `400` if the student is enrolled in a different course. `409` if attendance for that pair already exists.

### Attendance

#### `PATCH /api/attendances/:id`

Update `status` and/or `note`. At least one field is required. `note: null` clears the note. `status` must be `PRESENT`, `ABSENT`, or `LATE`.

```json
{
  "status": "PRESENT",
  "note": null
}
```

Response `200`: the updated attendance record, including student and session summaries. `404` if the record does not exist.

#### `DELETE /api/attendances/:id`

Delete one attendance record.

Response `204`. `404` if the record does not exist.
