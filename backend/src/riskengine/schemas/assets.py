"""Asset catalogue schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AssetOut(BaseModel):
    """A single asset in the catalogue."""

    model_config = ConfigDict(from_attributes=True)

    ticker: str
    name: str
    asset_class: str
    currency: str
