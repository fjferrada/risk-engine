"""Health-check endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine import __version__
from riskengine.api.deps import db_session

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "version": __version__}


@router.get("/health/db")
async def health_db(session: Annotated[AsyncSession, Depends(db_session)]) -> dict[str, str]:
    """Readiness probe that verifies database connectivity."""
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "reachable"}
