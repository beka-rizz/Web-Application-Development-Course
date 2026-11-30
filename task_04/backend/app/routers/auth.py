from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import create_token, hash_password, require_user, verify_password
from ..database import commit, get_db
from ..models import Profile, User
from ..schemas import Login, PasswordChange, Signup, UsernameUpdate
from ..serialize import user_json

router = APIRouter(prefix="/api/auth", tags=["auth"])


def load_user(db: Session, user_id: int) -> User:
    user = db.scalar(select(User).where(User.id == user_id).options(selectinload(User.profile)))
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def token_response(user: User):
    return {"token": create_token(user), "user": user_json(user)}


@router.post("/signup", status_code=201)
def signup(body: Signup, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.username == body.username)):
        raise HTTPException(status_code=409, detail="This username is already taken")
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = User(
        username=body.username,
        email=body.email,
        password_hash=hash_password(body.password),
    )
    user.profile = Profile(
        full_name=body.full_name or body.username,
        phone=None,
        bio=None,
    )
    db.add(user)
    commit(db, "This username or email is already taken")
    return token_response(load_user(db, user.id))


@router.post("/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.username).options(selectinload(User.profile)))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return token_response(user)


@router.get("/me")
def me(user: User = Depends(require_user), db: Session = Depends(get_db)):
    return user_json(load_user(db, user.id))


@router.patch("/me")
def update_username(
    body: UsernameUpdate,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    owner = db.scalar(select(User).where(User.username == body.username))
    if owner is not None and owner.id != user.id:
        raise HTTPException(status_code=409, detail="This username is already taken")
    stored = db.get(User, user.id)
    stored.username = body.username
    commit(db, "This username is already taken")
    return user_json(load_user(db, user.id))


@router.patch("/me/password")
def change_password(
    body: PasswordChange,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    stored = db.get(User, user.id)
    if stored is None or not verify_password(body.current_password, stored.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if body.new_password == body.current_password:
        raise HTTPException(
            status_code=400,
            detail="New password must be different from the current password",
        )
    stored.password_hash = hash_password(body.new_password)
    db.commit()
    return {"message": "Password updated"}
