"""Abstract base class for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator


@dataclass
class ModelInfo:
    """Information about an available model."""

    id: str
    name: str
    provider: str
    context_window: int = 128000
    max_output_tokens: int = 4096
    input_price_per_mtok: float = 0.0
    output_price_per_mtok: float = 0.0
    supports_tools: bool = True
    supports_vision: bool = False
    supports_streaming: bool = True

    @property
    def is_free(self) -> bool:
        return self.input_price_per_mtok == 0.0 and self.output_price_per_mtok == 0.0

    def format_context(self) -> str:
        """Format context window for display."""
        if self.context_window >= 1_000_000:
            return f"{self.context_window // 1_000_000}M"
        return f"{self.context_window // 1_000}K"

    def format_output(self) -> str:
        """Format max output tokens for display."""
        if self.max_output_tokens >= 1_000_000:
            return f"{self.max_output_tokens // 1_000_000}M"
        return f"{self.max_output_tokens // 1_000}K"

    def format_price(self) -> str:
        """Format pricing for display."""
        if self.is_free:
            return "Free"
        return f"${self.input_price_per_mtok:.2f}/${self.output_price_per_mtok:.2f} per MTok"

    def display_line(self) -> str:
        """Format for menu display."""
        return f"{self.name:<30s} CTX: {self.format_context():<6s} OUT: {self.format_output():<6s} {self.format_price()}"


@dataclass
class ChatMessage:
    """A message in the chat conversation."""

    role: str  # "system", "user", "assistant", "tool"
    content: str | None = None
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None
    name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to API-compatible dict."""
        d: dict[str, Any] = {"role": self.role}
        if self.content is not None:
            d["content"] = self.content
        if self.tool_calls:
            d["tool_calls"] = [tc.to_dict() for tc in self.tool_calls]
        if self.tool_call_id:
            d["tool_call_id"] = self.tool_call_id
        if self.name:
            d["name"] = self.name
        return d


@dataclass
class ToolCall:
    """A tool call from the LLM."""

    id: str
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        import json
        return {
            "id": self.id,
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": json.dumps(self.arguments),
            },
        }


@dataclass
class ChatResponse:
    """Response from the LLM."""

    content: str | None = None
    tool_calls: list[ToolCall] | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""
    finish_reason: str = ""

    @property
    def has_tool_calls(self) -> bool:
        return bool(self.tool_calls)


@dataclass
class StreamChunk:
    """A chunk from a streaming response."""

    content: str | None = None
    tool_calls_delta: list[dict[str, Any]] | None = None
    finish_reason: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


class BaseProvider(ABC):
    """Abstract base class for LLM providers."""

    name: str = ""
    display_name: str = ""
    requires_api_key: bool = True
    base_url: str = ""

    def __init__(self, api_key: str = "", base_url: str = ""):
        self._api_key = api_key
        if base_url:
            self.base_url = base_url

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """List available models from this provider."""
        ...

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        stream: bool = False,
    ) -> ChatResponse:
        """Send a chat completion request."""
        ...

    @abstractmethod
    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamChunk]:
        """Stream a chat completion response."""
        ...

    async def is_available(self) -> bool:
        """Check if this provider is available and configured."""
        try:
            models = await self.list_models()
            return len(models) > 0
        except Exception:
            return False
