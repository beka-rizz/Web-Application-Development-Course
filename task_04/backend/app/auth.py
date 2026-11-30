import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

JWT_SECRET = os.environ.get("JWT_SECRET", "").strip()
if not JWT_SECRET:
    raise RuntimeError("Missing environment variable JWT_SECRET")
JWT_EXPIRES_MINUTES = int(os.environ.get("JWT_EXPIRES_MINUTES", "1440"))
JWT_ALGORITHM = "HS256"
AUTH_HEADER = {"WWW-Authenticate": "Bearer"}

jwt_scheme = HTTPBearer(
    bearerFormat="JWT",
    scheme_name="JWT",
    description="Token returned by POST /api/auth/login or POST /api/auth/signup.",
)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_token(user: User) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRES_MINUTES)
    payload = {"sub": str(user.id), "username": user.username, "exp": expires}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def user_from_token(token: str, db: Session) -> User:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired", headers=AUTH_HEADER)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token", headers=AUTH_HEADER)

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid token", headers=AUTH_HEADER)

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found", headers=AUTH_HEADER)
    return user


def require_user(
    credentials: HTTPAuthorizationCredentials = Depends(jwt_scheme),
    db: Session = Depends(get_db),
) -> User:
    return user_from_token(credentials.credentials, db)
