"""Database access for the ingestor (SQLAlchemy Core, shared schema)."""

from __future__ import annotations

import datetime as dt

import pandas as pd
from sqlalchemy import (
    Column,
    Date,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    select,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from ingestor.config import get_settings

metadata = MetaData()

# Mirror of the tables owned by the backend (created via Alembic migrations).
assets = Table(
    "assets",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("ticker", String(32), unique=True),
    Column("name", String(128)),
    Column("asset_class", String(16)),
    Column("currency", String(8)),
)

prices = Table(
    "prices",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("asset_id", Integer),
    Column("date", Date),
    Column("close", Numeric(20, 8)),
    Column("adj_close", Numeric(20, 8)),
)

_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    return _engine


async def get_asset_ids(tickers: list[str]) -> dict[str, int]:
    """Map tickers to asset ids for tickers present in the catalogue."""
    async with get_engine().connect() as conn:
        result = await conn.execute(
            select(assets.c.ticker, assets.c.id).where(assets.c.ticker.in_(tickers))
        )
        return {row.ticker: row.id for row in result}


async def all_catalog_tickers() -> list[str]:
    async with get_engine().connect() as conn:
        result = await conn.execute(select(assets.c.ticker))
        return [row.ticker for row in result]


async def upsert_prices(asset_id: int, frame: pd.DataFrame) -> int:
    """Upsert a (date, close, adj_close) frame for one asset. Returns row count."""
    rows = [
        {
            "asset_id": asset_id,
            "date": _to_date(idx),
            "close": float(row["close"]),
            "adj_close": float(row["adj_close"]),
        }
        for idx, row in frame.iterrows()
    ]
    if not rows:
        return 0

    stmt = pg_insert(prices).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=["asset_id", "date"],
        set_={"close": stmt.excluded.close, "adj_close": stmt.excluded.adj_close},
    )
    async with get_engine().begin() as conn:
        await conn.execute(stmt)
    return len(rows)


def _to_date(value: object) -> dt.date:
    return pd.Timestamp(value).date()
