"""Price history queries returning tidy pandas structures."""

from __future__ import annotations

import datetime as dt

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.db.models import Asset, Price


async def get_price_frame(session: AsyncSession, tickers: list[str]) -> pd.DataFrame:
    """Return a wide DataFrame of adjusted-close prices (index=date, cols=ticker)."""
    if not tickers:
        return pd.DataFrame()

    stmt = (
        select(Asset.ticker, Price.date, Price.adj_close)
        .join(Price, Price.asset_id == Asset.id)
        .where(Asset.ticker.in_(tickers))
        .order_by(Price.date)
    )
    result = await session.execute(stmt)
    rows = result.all()
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows, columns=["ticker", "date", "adj_close"])
    df["adj_close"] = df["adj_close"].astype(float)
    df["date"] = pd.to_datetime(df["date"])
    wide = df.pivot(index="date", columns="ticker", values="adj_close")
    return wide.sort_index()


async def latest_dates(session: AsyncSession, tickers: list[str]) -> dict[str, dt.date]:
    """Most recent price date available per ticker."""
    if not tickers:
        return {}
    stmt = (
        select(Asset.ticker, func.max(Price.date))
        .join(Price, Price.asset_id == Asset.id)
        .where(Asset.ticker.in_(tickers))
        .group_by(Asset.ticker)
    )
    result = await session.execute(stmt)
    return dict(result.all())  # type: ignore[arg-type]
