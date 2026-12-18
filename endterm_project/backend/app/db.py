import asyncio
import logging
import os
from urllib.parse import quote_plus

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

log = logging.getLogger("streakline")

REQUIRED = ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")


def require_env():
    missing = [key for key in REQUIRED if not os.environ.get(key)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


def database_url():
    user = quote_plus(os.environ["DB_USER"])
    password = quote_plus(os.environ["DB_PASSWORD"])
    host = os.environ["DB_HOST"]
    port = os.environ.get("DB_PORT", "3306")
    name = quote_plus(os.environ["DB_NAME"])
    return f"mysql+aiomysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


def make_engine():
    return create_async_engine(
        database_url(),
        pool_recycle=3600,
        connect_args={"init_command": "SET time_zone = '+00:00'"},
    )


async def connect_engine():
    engine = make_engine()
    last_error = None
    for attempt in range(1, 31):
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            log.info("database connection ready")
            break
        except Exception as error:
            last_error = error
            log.info("waiting for database (%s/30)", attempt)
            if attempt == 30:
                await engine.dispose()
                raise last_error
            await asyncio.sleep(2)
    async with engine.connect() as connection:
        try:
            await connection.execute(text("SELECT id FROM users LIMIT 1"))
        except Exception:
            await engine.dispose()
            raise RuntimeError(
                "The users table is missing. If the database volume was created before this schema, run: docker compose down -v"
            )
    return engine


async def db_session(request: Request):
    factory = request.app.state.sessionmaker
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            try:
                await session.rollback()
            except Exception:
                log.exception("rollback failed")
            raise


def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
