"""The agent loop: drive the LLM, run tool calls, stream events back."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from riskengine.agent.prompts import SYSTEM_PROMPT
from riskengine.agent.provider import LLMProvider, TextDelta, ToolCallsReady
from riskengine.agent.tools import TOOL_SCHEMAS, ToolContext, ToolError, dispatch
from riskengine.logging import get_logger
from riskengine.schemas.agent import ChatMessage

log = get_logger(__name__)


@dataclass
class TokenEvent:
    """A streamed chunk of assistant text."""

    text: str


@dataclass
class ToolCallEvent:
    """The agent decided to call a tool."""

    name: str
    arguments: str


@dataclass
class ToolResultEvent:
    """A tool finished (successfully or not)."""

    name: str
    ok: bool
    detail: str


@dataclass
class ErrorEvent:
    """An unrecoverable error occurred during the turn."""

    message: str


@dataclass
class DoneEvent:
    """The turn is complete."""


AgentEvent = TokenEvent | ToolCallEvent | ToolResultEvent | ErrorEvent | DoneEvent


def _to_openai_messages(messages: list[ChatMessage]) -> list[dict[str, Any]]:
    convo: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    convo.extend({"role": m.role, "content": m.content} for m in messages)
    return convo


async def run_agent(
    provider: LLMProvider,
    messages: list[ChatMessage],
    tool_ctx: ToolContext,
    max_tool_calls: int,
) -> AsyncIterator[AgentEvent]:
    """Run one chat turn, yielding events until the model produces a final answer."""
    convo = _to_openai_messages(messages)

    try:
        for _ in range(max_tool_calls + 1):
            assistant_text = ""
            tool_calls = []

            async for ev in provider.stream(convo, TOOL_SCHEMAS):
                if isinstance(ev, TextDelta):
                    assistant_text += ev.text
                    yield TokenEvent(text=ev.text)
                elif isinstance(ev, ToolCallsReady):
                    tool_calls = ev.tool_calls

            if not tool_calls:
                yield DoneEvent()
                return

            convo.append(
                {
                    "role": "assistant",
                    "content": assistant_text or None,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.name, "arguments": tc.arguments},
                        }
                        for tc in tool_calls
                    ],
                }
            )

            for tc in tool_calls:
                yield ToolCallEvent(name=tc.name, arguments=tc.arguments)
                try:
                    result = await dispatch(tc.name, tc.arguments, tool_ctx)
                    content = json.dumps(result)
                    yield ToolResultEvent(name=tc.name, ok=True, detail="ok")
                except ToolError as exc:
                    # Expected, user-facing tool problem (bad args, missing data).
                    content = json.dumps({"error": str(exc)})
                    yield ToolResultEvent(name=tc.name, ok=False, detail=str(exc))
                except Exception as exc:
                    # Unexpected failure: report it back so the model can recover
                    # (e.g. retry with corrected arguments) instead of aborting.
                    log.warning("tool_call_failed", tool=tc.name, error=str(exc))
                    content = json.dumps({"error": f"Tool '{tc.name}' failed: {exc}"})
                    yield ToolResultEvent(name=tc.name, ok=False, detail=str(exc))

                convo.append({"role": "tool", "tool_call_id": tc.id, "content": content})

        # Tool-call budget exhausted: ask the model for a final answer with no tools.
        async for ev in provider.stream(convo, []):
            if isinstance(ev, TextDelta):
                yield TokenEvent(text=ev.text)
        yield DoneEvent()
    except Exception as exc:
        # Surface any provider/tool failure to the client as an error event.
        log.warning("agent_turn_failed", error=str(exc))
        yield ErrorEvent(message=str(exc))
