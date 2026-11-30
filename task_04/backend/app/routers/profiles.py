from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_user
from ..database import commit, get_db
from ..models import Profile, User
from ..schemas import ProfileCreate, ProfileReplace, ProfileUpdate
from ..serialize import profile_json

router = APIRouter(prefix="/api/profiles", tags=["profiles"], dependencies=[Depends(require_user)])


def profiles_query(profile_id: int | None = None):
    query = select(Profile).options(selectinload(Profile.user)).order_by(Profile.id)
    if profile_id is not None:
        query = query.where(Profile.id == profile_id)
    return query


def load_profile(db: Session, profile_id: int) -> Profile:
    profile = db.scalar(profiles_query(profile_id))
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.get("")
def list_profiles(db: Session = Depends(get_db)):
    profiles = db.scalars(profiles_query()).all()
    return [profile_json(profile) for profile in profiles]


@router.post("", status_code=201)
def create_profile(body: ProfileCreate, db: Session = Depends(get_db)):
    user = db.get(User, body.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    existing = db.scalar(select(Profile).where(Profile.user_id == body.user_id))
    if existing is not None:
        raise HTTPException(status_code=409, detail="This user already has a profile")
    profile = Profile(
        user_id=body.user_id,
        full_name=body.full_name,
        phone=body.phone,
        bio=body.bio,
    )
    db.add(profile)
    commit(db, "This user already has a profile")
    return profile_json(load_profile(db, profile.id))


@router.get("/{profile_id}")
def get_profile(profile_id: int = Path(gt=0), db: Session = Depends(get_db)):
    return profile_json(load_profile(db, profile_id))


@router.put("/{profile_id}")
def replace_profile(body: ProfileReplace, profile_id: int = Path(gt=0), db: Session = Depends(get_db)):
    profile = load_profile(db, profile_id)
    profile.full_name = body.full_name
    profile.phone = body.phone
    profile.bio = body.bio
    db.commit()
    return profile_json(load_profile(db, profile.id))


@router.patch("/{profile_id}")
def update_profile(body: ProfileUpdate, profile_id: int = Path(gt=0), db: Session = Depends(get_db)):
    profile = load_profile(db, profile_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.commit()
    return profile_json(load_profile(db, profile.id))


@router.delete("/{profile_id}", status_code=204)
def delete_profile(profile_id: int = Path(gt=0), db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    db.delete(profile)
    db.commit()
    return Response(status_code=204)
