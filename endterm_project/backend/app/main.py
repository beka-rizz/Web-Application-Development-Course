import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from app.db import connect_engine, require_env, session_factory
from app.errors import ApiError
from app.routes.auth import router as auth_router
from app.routes.categories import router as categories_router
from app.routes.checkins import router as checkins_router
from app.routes.habits import router as habits_router
from app.routes.health import router as health_router
from app.routes.public import router as public_router
from app.routes.summary import router as summary_router

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("streakline")


@asynccontextmanager
async def lifespan(app: FastAPI):
    require_env()
    engine = await connect_engine()
    app.state.engine = engine
    app.state.sessionmaker = session_factory(engine)
    yield
    await engine.dispose()


app = FastAPI(
    title="Streakline",
    version="2.0.0",
    summary="Personal habit tracker with accounts, categories, and a public board.",
    lifespan=lifespan,
)

origins = [
    item.strip()
    for item in os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:8080,http://localhost:5173",
    ).split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def no_store(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(ApiError)
async def api_error(_request, exc: ApiError):
    return JSONResponse(status_code=exc.status, content={"error": exc.message})


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return JSONResponse(status_code=404, content={"error": "Not found."})
    if exc.status_code == 405:
        return JSONResponse(status_code=405, content={"error": "Method not allowed."})
    return await http_exception_handler(request, exc)


@app.exception_handler(RequestValidationError)
async def validation_error(_request, _exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"error": "Request body must be valid JSON."})


@app.exception_handler(Exception)
async def unexpected(_request, exc: Exception):
    if isinstance(exc, ApiError):
        return JSONResponse(status_code=exc.status, content={"error": exc.message})
    if isinstance(exc, IntegrityError):
        log.exception("integrity error")
        return JSONResponse(status_code=409, content={"error": "That value is already in use."})
    if isinstance(exc, OperationalError):
        log.exception("database unavailable")
        return JSONResponse(status_code=503, content={"error": "Database unavailable."})
    log.exception("request failed")
    return JSONResponse(status_code=500, content={"error": "Unexpected server error."})


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(categories_router)
app.include_router(habits_router)
app.include_router(checkins_router)
app.include_router(public_router)
app.include_router(summary_router)
