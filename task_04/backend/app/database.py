import os
import time
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing environment variable {name}")
    return value


database_url = URL.create(
    "postgresql+psycopg",
    username=_required("POSTGRES_USER"),
    password=_required("POSTGRES_PASSWORD"),
    host=os.environ.get("POSTGRES_HOST", "db"),
    port=int(os.environ.get("POSTGRES_PORT", "5432")),
    database=_required("POSTGRES_DB"),
)

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={"options": "-c timezone=utc"},
)


@event.listens_for(Session, "before_flush")
def touch_updated_at(session, flush_context, instances):
    now = datetime.now(timezone.utc)
    for obj in list(session.dirty):
        if hasattr(obj, "updated_at"):
            obj.updated_at = now


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def wait_for_db():
    last_error = None
    for _ in range(30):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return
        except Exception as exc:
            last_error = exc
            time.sleep(1)
    raise RuntimeError(f"Database is not ready: {last_error}")


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def commit(db: Session, conflict: str = "This record conflicts with an existing one"):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=conflict)
