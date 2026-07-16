"""LLM provider abstraction.

A single OpenAI-compatible code path covers both Ollama (which exposes an
OpenAI-compatible API under ``/v1``) and OpenAI itself. The :class:`LLMProvider`
protocol keeps the agent loop decoupled from the concrete client, so an
Anthropic (or any other) backend can be added later without touching the loop.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from openai import AsyncOpenAI

from riskengine.config import Settings


@dataclass
class ToolCall:
    """A tool/function call requested by the model."""

    id: str
    name: str
    arguments: str  # raw JSON string as emitted by the model


@dataclass
class TextDelta:
    """A streamed chunk of assistant text."""

    text: str


@dataclass
class ToolCallsReady:
    """Emitted once the model finishes and requested one or more tool calls."""

    tool_calls: list[ToolCall] = field(default_factory=list)


# Events a provider streams back to the agent loop.
ProviderEvent = TextDelta | ToolCallsReady


@runtime_checkable
class LLMProvider(Protocol):
    """Streams a chat completion, optionally requesting tool calls."""

    def stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AsyncIterator[ProviderEvent]: ...


class OpenAICompatibleProvider:
    """Provider backed by any OpenAI-compatible chat-completions endpoint."""

    def __init__(self, client: AsyncOpenAI, model: str, temperature: float) -> None:
        self._client = client
        self._model = model
        self._temperature = temperature

    async def stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AsyncIterator[ProviderEvent]:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": self._temperature,
            "stream": True,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        stream = await self._client.chat.completions.create(**kwargs)

        # Tool-call fragments arrive as deltas keyed by index; accumulate them.
        pending: dict[int, dict[str, str]] = {}
        saw_tool_calls = False

        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta

            if delta.content:
                yield TextDelta(text=delta.content)

            for tc in delta.tool_calls or []:
                saw_tool_calls = True
                slot = pending.setdefault(tc.index, {"id": "", "name": "", "arguments": ""})
                if tc.id:
                    slot["id"] = tc.id
                if tc.function and tc.function.name:
                    slot["name"] = tc.function.name
                if tc.function and tc.function.arguments:
                    slot["arguments"] += tc.function.arguments

        if saw_tool_calls:
            calls = [
                ToolCall(id=slot["id"], name=slot["name"], arguments=slot["arguments"])
                for _, slot in sorted(pending.items())
                if slot["name"]
            ]
            if calls:
                yield ToolCallsReady(tool_calls=calls)


def build_provider(settings: Settings) -> LLMProvider:
    """Construct the configured provider (Ollama or OpenAI, both OpenAI-compatible)."""
    client = AsyncOpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)
    return OpenAICompatibleProvider(
        client=client,
        model=settings.llm_model,
        temperature=settings.llm_temperature,
    )
