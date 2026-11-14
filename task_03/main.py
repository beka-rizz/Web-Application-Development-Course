import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from database import Base, engine
from routers import attendances, courses, sessions, students

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Attendance API", redirect_slashes=False)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(sessions.router)
app.include_router(attendances.router)

FIELD_NAMES = {
    "first_name": "firstName",
    "last_name": "lastName",
    "student_number": "studentNumber",
    "student_id": "studentId",
}


def error_field(location):
    if not location:
        return "body"
    head = location[0]
    prefix = {"body": "body", "path": "params", "query": "query"}.get(head, str(head))
    parts = [FIELD_NAMES.get(str(part), str(part)) for part in location[1:]]
    if head == "path" and parts:
        parts = ["id" if part.endswith("_id") else part for part in parts]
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
    if any(error.get("type") == "json_invalid" for error in errors):
        return JSONResponse(status_code=400, content={"error": "Invalid JSON body"})
    return JSONResponse(
        status_code=400,
        content={
            "error": "Validation failed",
            "details": [
                {"field": error_field(error.get("loc", ())), "message": error_message(error.get("msg", "Invalid value"))}
                for error in errors
            ],
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and exc.detail == "Not Found":
        return JSONResponse(status_code=404, content={"error": "Route not found"})
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return JSONResponse(status_code=exc.status_code, content={"error": message})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=int(os.environ.get("PORT", "3000")))
