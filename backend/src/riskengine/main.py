"""RiskEngine FastAPI application."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from riskengine import __version__
from riskengine.api.routers import agent, assets, health, ingest, portfolio
from riskengine.config import get_settings
from riskengine.db.session import get_sessionmaker
from riskengine.logging import configure_logging, get_logger
from riskengine.repositories import assets as asset_repo

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    log.info("startup", version=__version__)
    try:
        async with get_sessionmaker()() as session:
            count = await asset_repo.seed_assets(session)
            log.info("assets_seeded", count=count)
    except Exception as exc:
        log.warning("asset_seed_failed", error=str(exc))
    yield
    log.info("shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RiskEngine API",
        version=__version__,
        summary="Historical VaR and portfolio risk analytics.",
        description=(
            "Compute Value-at-Risk (historical, parametric and Monte Carlo), "
            "Conditional VaR and a suite of risk/return metrics for a "
            "multi-asset portfolio. Interactive docs are auto-generated below."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        root_path=settings.api_root_path,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.backend_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(assets.router)
    app.include_router(portfolio.router)
    app.include_router(ingest.router)
    app.include_router(agent.router)

    return app


app = create_app()
