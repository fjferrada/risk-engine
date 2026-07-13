"""Ingestor FastAPI application with a scheduled daily refresh."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI
from pydantic import BaseModel, Field

from ingestor import __version__
from ingestor.config import get_settings
from ingestor.logging import configure_logging, get_logger
from ingestor.service import ingest_all, ingest_tickers

log = get_logger(__name__)
scheduler = AsyncIOScheduler()


class IngestRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=1)
    history_days: int = Field(default=1825, ge=30, le=7300)


class IngestResponse(BaseModel):
    status: str
    ingested: dict[str, int]
    errors: dict[str, str] = Field(default_factory=dict)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    log.info("ingestor_startup", version=__version__)

    async def _scheduled_job() -> None:
        await ingest_all(settings.ingest_history_days)

    scheduler.add_job(
        _scheduled_job,
        CronTrigger(hour=settings.ingest_schedule_hour, minute=0),
        id="daily_refresh",
        replace_existing=True,
    )
    scheduler.start()
    log.info("scheduler_started", hour=settings.ingest_schedule_hour)
    yield
    scheduler.shutdown(wait=False)
    log.info("ingestor_shutdown")


app = FastAPI(title="RiskEngine Ingestor", version=__version__, lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/ingest", response_model=IngestResponse)
async def ingest(request: IngestRequest) -> IngestResponse:
    tickers = [t.strip().upper() for t in request.tickers]
    ingested, errors = await ingest_tickers(tickers, request.history_days)
    status = "ok" if ingested else "no_data"
    return IngestResponse(status=status, ingested=ingested, errors=errors)
