"""Portfolio analysis endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.api.deps import db_session
from riskengine.schemas.portfolio import AnalyzeRequest, AnalyzeResponse
from riskengine.services import portfolio as portfolio_service

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_portfolio(
    request: AnalyzeRequest,
    session: Annotated[AsyncSession, Depends(db_session)],
) -> AnalyzeResponse:
    """Compute VaR (historical, parametric, Monte Carlo) and risk metrics.

    If price history is missing or stale, ingestion is triggered automatically
    before the analysis runs.
    """
    try:
        return await portfolio_service.analyze(session, request)
    except portfolio_service.AnalysisError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
