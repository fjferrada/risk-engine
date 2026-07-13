"""Asset catalogue queries."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.db.models import Asset
from riskengine.seed import SEED_ASSETS


async def list_assets(session: AsyncSession) -> list[Asset]:
    result = await session.execute(select(Asset).order_by(Asset.asset_class, Asset.ticker))
    return list(result.scalars().all())


async def get_by_tickers(session: AsyncSession, tickers: list[str]) -> list[Asset]:
    if not tickers:
        return []
    result = await session.execute(select(Asset).where(Asset.ticker.in_(tickers)))
    return list(result.scalars().all())


async def seed_assets(session: AsyncSession) -> int:
    """Idempotently insert the seed catalogue. Returns number of rows upserted."""
    rows = [
        {
            "ticker": a.ticker,
            "name": a.name,
            "asset_class": a.asset_class,
            "currency": a.currency,
        }
        for a in SEED_ASSETS
    ]
    stmt = pg_insert(Asset).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Asset.ticker],
        set_={"name": stmt.excluded.name, "asset_class": stmt.excluded.asset_class},
    )
    await session.execute(stmt)
    await session.commit()
    return len(rows)
