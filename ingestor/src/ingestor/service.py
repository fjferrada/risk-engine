"""Ingestion orchestration: fetch prices and persist them."""

from __future__ import annotations

import asyncio

from ingestor.db import all_catalog_tickers, get_asset_ids, upsert_prices
from ingestor.fetch import fetch_prices
from ingestor.logging import get_logger

log = get_logger(__name__)


async def ingest_tickers(
    tickers: list[str], history_days: int
) -> tuple[dict[str, int], dict[str, str]]:
    """Fetch and persist prices for ``tickers``.

    Returns ``(ingested, errors)`` where ingested maps ticker -> rows written and
    errors maps ticker -> error message.
    """
    asset_ids = await get_asset_ids(tickers)
    ingested: dict[str, int] = {}
    errors: dict[str, str] = {}

    for ticker in tickers:
        asset_id = asset_ids.get(ticker)
        if asset_id is None:
            errors[ticker] = "ticker not in catalogue"
            continue
        try:
            # yfinance is synchronous/blocking; run it off the event loop.
            frame = await asyncio.to_thread(fetch_prices, ticker, history_days)
            count = await upsert_prices(asset_id, frame)
            ingested[ticker] = count
            log.info("ingested", ticker=ticker, rows=count)
        except Exception as exc:
            errors[ticker] = str(exc)
            log.warning("ingest_failed", ticker=ticker, error=str(exc))

    return ingested, errors


async def ingest_all(history_days: int) -> tuple[dict[str, int], dict[str, str]]:
    """Refresh every asset in the catalogue (used by the scheduler)."""
    tickers = await all_catalog_tickers()
    log.info("scheduled_refresh_start", count=len(tickers))
    return await ingest_tickers(tickers, history_days)
