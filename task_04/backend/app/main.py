import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .database import Base, engine, wait_for_db
from .routers import attendances, auth, courses, profiles, sessions, students
from .seed import seed_if_empty

logger = logging.getLogger("attendance")

FIELD_NAMES = {
    "first_name": "firstName",
    "last_name": "lastName",
    "student_number": "studentNumber",
    "student_id": "studentId",
    "session_id": "sessionId",
    "course_id": "courseId",
    "user_id": "userId",
    "full_name": "fullName",
    "current_password": "currentPassword",
    "new_password": "newPassword",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)
    seed_if_empty()
    yield


app = FastAPI(
    title="Attendance API",
    version="1.0.0",
    description=(
        "Attendance board extended with accounts, profiles, and JWT. "
        "GET /api/courses and GET /api/courses/{id} are public. "
        "Every other data endpoint, and every POST, PUT, PATCH, and DELETE, requires a Bearer token. "
        "POST /api/auth/signup and POST /api/auth/login are the public calls that issue that token."
    ),
    redirect_slashes=False,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(sessions.router)
app.include_router(attendances.router)
app.include_router(profiles.router)


def error_field(location):
    if not location:
        return "body"
    head = location[0]
    prefix = {"body": "body", "path": "params", "query": "query"}.get(head, str(head))
    parts = [FIELD_NAMES.get(str(part), str(part)) for part in location[1:]]
    if head == "path" and parts:
        parts = ["id" if part.endswith("_id") or part.endswith("Id") else part for part in parts]
    if not parts:
        return prefix
    return prefix + "." + ".".join(parts)


def error_message(message):
    prefix = "Value error, "
    if message.startswith(prefix):
        return message[len(prefix) :]
    return message


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    if any(str(error.get("type", "")).startswith("json_") for error in errors):
        return JSONResponse(status_code=400, content={"error": "Invalid JSON body"})
    return JSONResponse(
        status_code=400,
        content={
            "error": "Validation failed",
            "details": [
                {
                    "field": error_field(error.get("loc", ())),
                    "message": error_message(error.get("msg", "Invalid value")),
                }
                for error in errors
            ],
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if exc.detail == "Not authenticated" and exc.status_code in (401, 403):
        return JSONResponse(
            status_code=401,
            content={"error": "Authentication required"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    if exc.status_code == 404 and exc.detail == "Not Found":
        return JSONResponse(status_code=404, content={"error": "Route not found"})
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return JSONResponse(status_code=exc.status_code, content={"error": message}, headers=exc.headers)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    if isinstance(exc, StarletteHTTPException):
        return await http_error(request, exc)
    logger.exception("Unhandled error")
    return JSONResponse(status_code=500, content={"error": "Unexpected server error"})


@app.get("/")
def root():
    return {"service": "Attendance API", "docs": "/docs", "health": "/api/health"}


@app.get("/api/health")
def health():
    return {"status": "ok"}
