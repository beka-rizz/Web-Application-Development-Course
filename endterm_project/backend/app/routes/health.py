from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import db_session

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check that the API can reach MySQL")
async def health(session: AsyncSession = Depends(db_session)):
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "up"}
