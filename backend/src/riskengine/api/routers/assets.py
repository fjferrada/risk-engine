"""Asset catalogue endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.api.deps import db_session
from riskengine.repositories import assets as asset_repo
from riskengine.schemas.assets import AssetOut

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=list[AssetOut])
async def list_assets(
    session: Annotated[AsyncSession, Depends(db_session)],
) -> list[AssetOut]:
    """List all assets available to build a portfolio."""
    assets = await asset_repo.list_assets(session)
    return [AssetOut.model_validate(a) for a in assets]
