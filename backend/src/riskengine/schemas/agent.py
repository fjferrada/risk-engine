"""AI Risk Analyst chat schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from riskengine.schemas.portfolio import Position


class ChatMessage(BaseModel):
    """A single conversation turn."""

    role: Literal["user", "assistant"]
    content: str


class PortfolioContext(BaseModel):
    """The user's current portfolio, used as defaults for the analysis tool."""

    positions: list[Position] = Field(default_factory=list)
    confidence_levels: list[float] = Field(default=[0.95, 0.99])
    horizon_days: int = Field(default=1, ge=1, le=250)
    lookback_days: int | None = Field(default=None, ge=30)
    benchmark: str | None = Field(default="SPY")


class AgentChatRequest(BaseModel):
    """Request body for a streamed chat turn with the AI Risk Analyst."""

    messages: list[ChatMessage] = Field(..., min_length=1)
    context: PortfolioContext = Field(default_factory=PortfolioContext)
