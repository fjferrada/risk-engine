"""AI Risk Analyst chat endpoint (Server-Sent Events)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from riskengine.agent.loop import (
    DoneEvent,
    ErrorEvent,
    TokenEvent,
    ToolCallEvent,
    ToolResultEvent,
    run_agent,
)
from riskengine.agent.provider import build_provider
from riskengine.agent.tools import ToolContext
from riskengine.api.deps import db_session
from riskengine.config import get_settings
from riskengine.schemas.agent import AgentChatRequest

router = APIRouter(prefix="/agent", tags=["agent"])


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat")
async def chat(
    request: AgentChatRequest,
    session: Annotated[AsyncSession, Depends(db_session)],
) -> StreamingResponse:
    """Stream a chat turn with the AI Risk Analyst as Server-Sent Events.

    Emitted events: ``token`` (text delta), ``tool_call``, ``tool_result``,
    ``error`` and ``done``.
    """
    settings = get_settings()
    provider = build_provider(settings)
    tool_ctx = ToolContext(session=session, portfolio=request.context)

    async def event_stream() -> AsyncIterator[str]:
        async for ev in run_agent(
            provider=provider,
            messages=request.messages,
            tool_ctx=tool_ctx,
            max_tool_calls=settings.agent_max_tool_calls,
        ):
            if isinstance(ev, TokenEvent):
                yield _sse("token", {"text": ev.text})
            elif isinstance(ev, ToolCallEvent):
                yield _sse("tool_call", {"name": ev.name, "arguments": ev.arguments})
            elif isinstance(ev, ToolResultEvent):
                yield _sse("tool_result", {"name": ev.name, "ok": ev.ok, "detail": ev.detail})
            elif isinstance(ev, ErrorEvent):
                yield _sse("error", {"message": ev.message})
            elif isinstance(ev, DoneEvent):
                yield _sse("done", {})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
