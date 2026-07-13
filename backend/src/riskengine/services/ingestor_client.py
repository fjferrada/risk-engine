"""Thin HTTP client for the ingestor service."""

from __future__ import annotations

import httpx

from riskengine.config import get_settings
from riskengine.logging import get_logger

log = get_logger(__name__)


async def trigger_ingest(tickers: list[str], history_days: int = 1825) -> dict[str, int]:
    """Ask the ingestor to fetch and persist price history for ``tickers``.

    Returns a mapping of ticker -> number of rows ingested. Failures are logged
    and swallowed so a flaky data source never breaks an analysis request that
    can still proceed with cached data.
    """
    settings = get_settings()
    url = f"{settings.ingestor_url.rstrip('/')}/ingest"
    payload = {"tickers": tickers, "history_days": history_days}
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("ingested", {})
    except (httpx.HTTPError, ValueError) as exc:
        log.warning("ingestor_call_failed", error=str(exc), tickers=tickers)
        return {}
