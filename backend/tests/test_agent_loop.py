"""Tests for the agent loop control flow, using a fake provider (no network)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest

from riskengine.agent import loop as loop_module
from riskengine.agent.loop import (
    DoneEvent,
    TokenEvent,
    ToolCallEvent,
    ToolResultEvent,
    run_agent,
)
from riskengine.agent.provider import ProviderEvent, TextDelta, ToolCall, ToolCallsReady
from riskengine.agent.tools import ANALYZE_PORTFOLIO, ToolContext
from riskengine.schemas.agent import ChatMessage, PortfolioContext


class ScriptedProvider:
    """Yields a predefined list of event batches, one batch per stream() call."""

    def __init__(self, script: list[list[ProviderEvent]]) -> None:
        self._script = script
        self.calls = 0

    async def stream(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> AsyncIterator[ProviderEvent]:
        batch = self._script[self.calls]
        self.calls += 1
        for ev in batch:
            yield ev


def _ctx() -> ToolContext:
    return ToolContext(session=None, portfolio=PortfolioContext())  # type: ignore[arg-type]


async def _collect(gen: AsyncIterator[Any]) -> list[Any]:
    return [ev async for ev in gen]


async def test_plain_answer_without_tools() -> None:
    provider = ScriptedProvider([[TextDelta("Hello "), TextDelta("world")]])
    events = await _collect(
        run_agent(provider, [ChatMessage(role="user", content="hi")], _ctx(), max_tool_calls=4)
    )

    assert [e.text for e in events if isinstance(e, TokenEvent)] == ["Hello ", "world"]
    assert isinstance(events[-1], DoneEvent)


async def test_tool_call_then_final_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_dispatch(name: str, arguments: str, ctx: ToolContext) -> dict[str, Any]:
        assert name == ANALYZE_PORTFOLIO
        return {"total_value": 10_000.0}

    monkeypatch.setattr(loop_module, "dispatch", fake_dispatch)

    provider = ScriptedProvider(
        [
            [ToolCallsReady([ToolCall(id="c1", name=ANALYZE_PORTFOLIO, arguments="{}")])],
            [TextDelta("Your VaR is ...")],
        ]
    )
    events = await _collect(
        run_agent(provider, [ChatMessage(role="user", content="risk?")], _ctx(), max_tool_calls=4)
    )

    tool_calls = [e for e in events if isinstance(e, ToolCallEvent)]
    tool_results = [e for e in events if isinstance(e, ToolResultEvent)]
    assert len(tool_calls) == 1 and tool_calls[0].name == ANALYZE_PORTFOLIO
    assert len(tool_results) == 1 and tool_results[0].ok is True
    assert any(isinstance(e, TokenEvent) for e in events)
    assert isinstance(events[-1], DoneEvent)
    assert provider.calls == 2


async def test_tool_error_is_reported_but_loop_continues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from riskengine.agent.tools import ToolError

    async def failing_dispatch(name: str, arguments: str, ctx: ToolContext) -> dict[str, Any]:
        raise ToolError("boom")

    monkeypatch.setattr(loop_module, "dispatch", failing_dispatch)

    provider = ScriptedProvider(
        [
            [ToolCallsReady([ToolCall(id="c1", name=ANALYZE_PORTFOLIO, arguments="{}")])],
            [TextDelta("Sorry, that failed.")],
        ]
    )
    events = await _collect(
        run_agent(provider, [ChatMessage(role="user", content="risk?")], _ctx(), max_tool_calls=4)
    )

    tool_results = [e for e in events if isinstance(e, ToolResultEvent)]
    assert len(tool_results) == 1 and tool_results[0].ok is False
    assert isinstance(events[-1], DoneEvent)


async def test_unexpected_tool_exception_is_not_fatal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def boom_dispatch(name: str, arguments: str, ctx: ToolContext) -> dict[str, Any]:
        raise TypeError("string indices must be integers, not 'str'")

    monkeypatch.setattr(loop_module, "dispatch", boom_dispatch)

    provider = ScriptedProvider(
        [
            [ToolCallsReady([ToolCall(id="c1", name=ANALYZE_PORTFOLIO, arguments="{}")])],
            [TextDelta("Let me try again differently.")],
        ]
    )
    events = await _collect(
        run_agent(provider, [ChatMessage(role="user", content="risk?")], _ctx(), max_tool_calls=4)
    )

    # The unexpected error is reported as a failed tool result, and the turn
    # completes normally (no fatal ErrorEvent).
    tool_results = [e for e in events if isinstance(e, ToolResultEvent)]
    assert len(tool_results) == 1 and tool_results[0].ok is False
    assert not any(type(e).__name__ == "ErrorEvent" for e in events)
    assert isinstance(events[-1], DoneEvent)
