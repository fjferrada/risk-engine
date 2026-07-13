"""On-demand ingestion trigger (proxies to the ingestor service)."""

from __future__ import annotations

from fastapi import APIRouter

from riskengine.schemas.portfolio import IngestRequest, IngestResponse
from riskengine.services.ingestor_client import trigger_ingest

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("", response_model=IngestResponse)
async def ingest(request: IngestRequest) -> IngestResponse:
    """Fetch and persist fresh price history for the requested tickers."""
    ingested = await trigger_ingest(request.tickers, history_days=request.history_days)
    status = "ok" if ingested else "no_data"
    return IngestResponse(status=status, ingested=ingested)
