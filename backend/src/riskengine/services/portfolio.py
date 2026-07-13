"""Portfolio analysis service."""

from __future__ import annotations

import dataclasses
import datetime as dt

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.config import get_settings
from riskengine.domain.risk import analyze_portfolio
from riskengine.logging import get_logger
from riskengine.repositories import assets as asset_repo
from riskengine.repositories import prices as price_repo
from riskengine.schemas.portfolio import AnalyzeRequest, AnalyzeResponse
from riskengine.services.ingestor_client import trigger_ingest

log = get_logger(__name__)

# Data is considered stale if the newest observation is older than this many days.
_STALENESS_DAYS = 5
# History window requested from the ingestor when backfilling missing data.
_DEFAULT_HISTORY_DAYS = 1825


class AnalysisError(Exception):
    """Raised when a portfolio cannot be analysed (bad input or missing data)."""


async def analyze(session: AsyncSession, request: AnalyzeRequest) -> AnalyzeResponse:
    tickers = [p.ticker for p in request.positions]
    amounts = pd.Series({p.ticker: p.usd_amount for p in request.positions}, dtype=float)

    known = {a.ticker for a in await asset_repo.get_by_tickers(session, tickers)}
    unknown = [t for t in tickers if t not in known]
    if unknown:
        raise AnalysisError(f"Unknown tickers: {', '.join(unknown)}")

    benchmark = request.benchmark.strip().upper() if request.benchmark else None
    fetch_tickers = tickers + ([benchmark] if benchmark and benchmark not in tickers else [])

    await _ensure_fresh_data(session, fetch_tickers, request.lookback_days)

    prices = await price_repo.get_price_frame(session, fetch_tickers)
    if prices.empty:
        raise AnalysisError(
            "No price data available yet. Try again in a moment while data is fetched."
        )

    prices = _apply_lookback(prices, request.lookback_days)

    benchmark_returns = None
    if benchmark and benchmark in prices.columns:
        benchmark_returns = prices[benchmark].pct_change().dropna()

    portfolio_prices = prices[[t for t in tickers if t in prices.columns]]
    missing = [t for t in tickers if t not in portfolio_prices.columns]
    if missing:
        raise AnalysisError(f"No price history for: {', '.join(missing)}")

    settings = get_settings()
    try:
        analysis = analyze_portfolio(
            prices=portfolio_prices,
            amounts=amounts[portfolio_prices.columns],
            confidence_levels=tuple(request.confidence_levels),
            horizon_days=request.horizon_days,
            periods_per_year=settings.trading_days_per_year,
            risk_free_rate=settings.risk_free_rate,
            benchmark_returns=benchmark_returns,
        )
    except ValueError as exc:
        raise AnalysisError(str(exc)) from exc

    return AnalyzeResponse(**dataclasses.asdict(analysis))


async def _ensure_fresh_data(
    session: AsyncSession, tickers: list[str], lookback_days: int | None
) -> None:
    """Trigger ingestion for tickers with missing or stale price history."""
    latest = await price_repo.latest_dates(session, tickers)
    today = dt.date.today()
    stale: list[str] = []
    for ticker in tickers:
        last = latest.get(ticker)
        if last is None or (today - last).days > _STALENESS_DAYS:
            stale.append(ticker)

    if stale:
        history_days = max(lookback_days or 0, _DEFAULT_HISTORY_DAYS)
        log.info("triggering_ingest", tickers=stale, history_days=history_days)
        await trigger_ingest(stale, history_days=history_days)
        session.expire_all()


def _apply_lookback(prices: pd.DataFrame, lookback_days: int | None) -> pd.DataFrame:
    if lookback_days is None:
        return prices
    cutoff = prices.index.max() - pd.Timedelta(days=lookback_days)
    return prices.loc[prices.index >= cutoff]
