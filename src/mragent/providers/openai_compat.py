"""OpenAI-compatible provider base — used by Ollama, NVIDIA, OpenRouter, OpenAI, Grok, Qwen."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

from openai import AsyncOpenAI

from mragent.providers.base import (
    BaseProvider,
    ChatResponse,
    ModelInfo,
    StreamChunk,
    ToolCall,
)


class OpenAICompatibleProvider(BaseProvider):
    """Base class for all providers that expose an OpenAI-compatible API.

    This covers: Ollama, NVIDIA NIM, OpenRouter, OpenAI, xAI/Grok, Qwen/DashScope.
    """

    # Subclasses override these
    name: str = "openai_compatible"
    display_name: str = "OpenAI Compatible"
    default_models: list[ModelInfo] = []

    def __init__(self, api_key: str = "", base_url: str = ""):
        super().__init__(api_key=api_key, base_url=base_url)
        self._client: AsyncOpenAI | None = None

    def _get_client(self) -> AsyncOpenAI:
        """Get or create the async OpenAI client."""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self._api_key or "not-needed",
                base_url=self.base_url,
            )
        return self._client

    async def list_models(self) -> list[ModelInfo]:
        """List available models. Tries API first, falls back to defaults."""
        try:
            client = self._get_client()
            response = await client.models.list()
            models = []
            for m in response.data:
                # Try to find in our known defaults for metadata
                known = next((d for d in self.default_models if d.id == m.id), None)
                if known:
                    models.append(known)
                else:
                    models.append(ModelInfo(
                        id=m.id,
                        name=m.id,
                        provider=self.name,
                    ))
            return models if models else self.default_models
        except Exception:
            return self.default_models

    async def chat(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> ChatResponse:
        """Send a non-streaming chat completion request."""
        client = self._get_client()

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        response = await client.chat.completions.create(**kwargs)
        choice = response.choices[0]

        # Parse tool calls if present
        tool_calls = None
        if choice.message.tool_calls:
            tool_calls = []
            for tc in choice.message.tool_calls:
                try:
                    args = json.loads(tc.function.arguments)
                except (json.JSONDecodeError, TypeError):
                    args = {}
                tool_calls.append(ToolCall(
                    id=tc.id,
                    name=tc.function.name,
                    arguments=args,
                ))

        return ChatResponse(
            content=choice.message.content,
            tool_calls=tool_calls,
            input_tokens=getattr(response.usage, "prompt_tokens", 0) if response.usage else 0,
            output_tokens=getattr(response.usage, "completion_tokens", 0) if response.usage else 0,
            model=response.model,
            finish_reason=choice.finish_reason or "",
        )

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamChunk]:
        """Stream a chat completion response."""
        client = self._get_client()

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            stream = await client.chat.completions.create(**kwargs)

            # Accumulate tool call deltas
            accumulated_tool_calls: dict[int, dict[str, Any]] = {}

            async for chunk in stream:
                if not chunk.choices:
                    # Usage-only chunk (final)
                    if chunk.usage:
                        yield StreamChunk(
                            input_tokens=chunk.usage.prompt_tokens,
                            output_tokens=chunk.usage.completion_tokens,
                        )
                    continue

                delta = chunk.choices[0].delta
                finish_reason = chunk.choices[0].finish_reason

                # Content delta
                content = getattr(delta, "content", None)

                # Tool call deltas
                if hasattr(delta, "tool_calls") and delta.tool_calls:
                    for tc_delta in delta.tool_calls:
                        idx = tc_delta.index
                        if idx not in accumulated_tool_calls:
                            accumulated_tool_calls[idx] = {
                                "id": "",
                                "name": "",
                                "arguments": "",
                            }
                        if tc_delta.id:
                            accumulated_tool_calls[idx]["id"] = tc_delta.id
                        if tc_delta.function:
                            if tc_delta.function.name:
                                accumulated_tool_calls[idx]["name"] = tc_delta.function.name
                            if tc_delta.function.arguments:
                                accumulated_tool_calls[idx]["arguments"] += tc_delta.function.arguments

                # Yield content chunks
                if content:
                    yield StreamChunk(content=content)

                # When finished, yield final chunk with tool calls
                if finish_reason:
                    tool_calls_final = None
                    if accumulated_tool_calls:
                        tool_calls_final = list(accumulated_tool_calls.values())

                    yield StreamChunk(
                        finish_reason=finish_reason,
                        tool_calls_delta=tool_calls_final,
                    )
        except Exception as e:
            yield StreamChunk(content=f"\n\n[Error: {str(e)}]", finish_reason="error")
