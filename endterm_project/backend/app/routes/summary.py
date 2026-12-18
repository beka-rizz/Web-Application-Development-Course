from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth_service import require_user
from app.db import db_session
from app.models import User
from app.streaks import summarize_user
from app.validate import require_as_of

router = APIRouter(tags=["Summary"])


@router.get("/summary", summary="Today's counts for the signed-in account")
async def summary(
    request: Request,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(db_session),
):
    return await summarize_user(session, user.id, require_as_of(request.query_params.get("as_of")))
