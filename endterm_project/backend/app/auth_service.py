import asyncio
import hashlib
import os
import secrets
from datetime import timedelta

import bcrypt
from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import db_session
from app.errors import ApiError
from app.models import AuthSession, User
from app.validate import utc_now

COOKIE = "streakline_session"
SESSION_DAYS = 14

_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt(rounds=12)).decode("ascii")


def _hash(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def _check(password, hashed):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("ascii"))
    except ValueError:
        return False


async def hash_password(password):
    return await asyncio.to_thread(_hash, password)


async def verify_password(password, hashed):
    return await asyncio.to_thread(_check, password, hashed)


def new_token():
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return token, digest


def read_token(request: Request):
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        candidate = header[7:].strip()
        if candidate:
            return candidate
    cookie = request.cookies.get(COOKIE, "")
    return cookie or None


async def user_for_token(session: AsyncSession, token):
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    auth_session = await session.scalar(select(AuthSession).where(AuthSession.token_hash == digest))
    if auth_session is None:
        return None
    if _naive(auth_session.expires_at) < utc_now():
        return None
    return await session.get(User, auth_session.user_id)


async def optional_user(
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> User | None:
    token = read_token(request)
    if not token:
        return None
    return await user_for_token(session, token)


async def require_user(
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> User:
    user = await optional_user(request, session)
    if user is None:
        raise ApiError(401, "Sign in to continue.")
    return user


async def find_user_by_email(session, email):
    return await session.scalar(select(User).where(User.email == email))


async def open_session(session, user):
    token, digest = new_token()
    now = utc_now()
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=digest,
            expires_at=now + timedelta(days=SESSION_DAYS),
            created_at=now,
        )
    )
    await session.flush()
    return token


async def close_session(session, token):
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    auth_session = await session.scalar(select(AuthSession).where(AuthSession.token_hash == digest))
    if auth_session is not None:
        await session.delete(auth_session)
        await session.flush()


def set_session_cookie(response, token):
    secure = os.environ.get("COOKIE_SECURE", "").lower() in ("1", "true", "yes")
    response.set_cookie(
        key=COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=SESSION_DAYS * 24 * 60 * 60,
        path="/",
    )


def clear_session_cookie(response):
    response.delete_cookie(COOKIE, path="/", samesite="lax")


async def reject_unknown_login(password):
    await verify_password(password, _DUMMY_HASH)
    raise ApiError(401, "Email or password is incorrect.")


def _naive(value):
    if value is not None and getattr(value, "tzinfo", None) is not None:
        return value.replace(tzinfo=None)
    return value
