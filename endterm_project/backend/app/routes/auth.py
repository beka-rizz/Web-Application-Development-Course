from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import JSONResponse, Response

from app.auth_service import (
    clear_session_cookie,
    close_session,
    find_user_by_email,
    hash_password,
    open_session,
    read_token,
    reject_unknown_login,
    require_user,
    set_session_cookie,
    verify_password,
)
from app.db import db_session
from app.errors import ApiError
from app.models import User
from app.parsing import parse_login, parse_signup, read_json
from app.serialize import user_json
from app.validate import parse_email, parse_password, parse_text, utc_now

router = APIRouter(prefix="/auth", tags=["Auth"])


def session_response(user, token, status_code):
    response = JSONResponse({"user": user_json(user), "token": token}, status_code=status_code)
    set_session_cookie(response, token)
    return response


@router.post("/signup", status_code=201, summary="Create an account and sign in")
async def signup(request: Request, session: AsyncSession = Depends(db_session)):
    fields = parse_signup(await read_json(request))
    password_hash = await hash_password(fields["password"])
    existing = await find_user_by_email(session, fields["email"])
    if existing is not None:
        raise ApiError(409, "An account with this email already exists.")
    now = utc_now()
    user = User(
        email=fields["email"],
        display_name=fields["display_name"],
        password_hash=password_hash,
        created_at=now,
        updated_at=now,
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError as error:
        raise ApiError(409, "An account with this email already exists.") from error
    token = await open_session(session, user)
    return session_response(user, token, 201)


@router.post("/login", summary="Sign in and open a session")
async def login(request: Request, session: AsyncSession = Depends(db_session)):
    email, password = parse_login(await read_json(request))
    user = await find_user_by_email(session, email)
    if user is None:
        await reject_unknown_login(password)
    if not await verify_password(password, user.password_hash):
        raise ApiError(401, "Email or password is incorrect.")
    token = await open_session(session, user)
    return session_response(user, token, 200)


@router.post("/logout", status_code=204, summary="End the current session")
async def logout(request: Request, session: AsyncSession = Depends(db_session)):
    token = read_token(request)
    if not token:
        raise ApiError(401, "Sign in to continue.")
    await close_session(session, token)
    response = Response(status_code=204)
    clear_session_cookie(response)
    return response


@router.get("/me", summary="Read the signed-in account")
async def me(user: User = Depends(require_user)):
    return user_json(user)


@router.patch("/me", summary="Update the signed-in account")
async def patch_me(
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    body = await read_json(request)
    if not any(key in body for key in ("display_name", "email", "password")):
        raise ApiError(400, "Provide a field to update.")
    if "password" in body and "current_password" not in body:
        raise ApiError(400, "Enter your current password to set a new one.")
    if "email" in body and "current_password" not in body:
        raise ApiError(400, "Enter your current password to change your email.")
    if "email" in body or "password" in body:
        current = body.get("current_password")
        if not isinstance(current, str) or not await verify_password(current, user.password_hash):
            raise ApiError(400, "Current password is incorrect.")
    if "display_name" in body:
        user.display_name = parse_text(body.get("display_name"), "display_name", 60, required=True)
    if "email" in body:
        email = parse_email(body.get("email"))
        if email != user.email:
            other = await find_user_by_email(session, email)
            if other is not None:
                raise ApiError(409, "An account with this email already exists.")
            user.email = email
    if "password" in body:
        user.password_hash = await hash_password(parse_password(body.get("password")))
    user.updated_at = utc_now()
    try:
        await session.flush()
    except IntegrityError as error:
        raise ApiError(409, "An account with this email already exists.") from error
    return user_json(user)
