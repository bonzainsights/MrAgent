"""Anthropic provider — uses native SDK since Anthropic API is not fully OpenAI-compatible."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

from mragent.providers.base import (
    BaseProvider,
    ChatResponse,
    ModelInfo,
    StreamChunk,
    ToolCall,
)


class AnthropicProvider(BaseProvider):
    """Anthropic provider — Claude models via native SDK."""

    name = "anthropic"
    display_name = "Anthropic"
    requires_api_key = True
    base_url = "https://api.anthropic.com"

    default_models = [
        ModelInfo(id="claude-sonnet-4-20250514", name="Claude Sonnet 4", provider="anthropic",
                  context_window=200000, max_output_tokens=8192,
                  input_price_per_mtok=3.00, output_price_per_mtok=15.00,
                  supports_tools=True, supports_vision=True),
        ModelInfo(id="claude-opus-4-20250514", name="Claude Opus 4", provider="anthropic",
                  context_window=200000, max_output_tokens=32000,
                  input_price_per_mtok=15.00, output_price_per_mtok=75.00,
                  supports_tools=True, supports_vision=True),
        ModelInfo(id="claude-3-5-haiku-20241022", name="Claude 3.5 Haiku", provider="anthropic",
                  context_window=200000, max_output_tokens=8192,
                  input_price_per_mtok=0.80, output_price_per_mtok=4.00,
                  supports_tools=True, supports_vision=True),
    ]

    def __init__(self, api_key: str = "", base_url: str = ""):
        super().__init__(api_key=api_key, base_url=base_url)
        self._client = None

    def _get_client(self):
        """Get or create the async Anthropic client."""
        if self._client is None:
            import anthropic
            self._client = anthropic.AsyncAnthropic(api_key=self._api_key)
        return self._client

    async def list_models(self) -> list[ModelInfo]:
        """List available Anthropic models."""
        # Anthropic doesn't have a model listing API, return defaults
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
        """Send a chat completion request to Anthropic."""
        client = self._get_client()

        # Separate system message from conversation
        system_msg = ""
        conv_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg.get("content", "")
            else:
                conv_messages.append(self._convert_message(msg))

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": conv_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_msg:
            kwargs["system"] = system_msg
        if tools:
            kwargs["tools"] = self._convert_tools(tools)

        response = await client.messages.create(**kwargs)

        # Parse response
        content = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append(ToolCall(
                    id=block.id,
                    name=block.name,
                    arguments=block.input if isinstance(block.input, dict) else {},
                ))

        return ChatResponse(
            content=content if content else None,
            tool_calls=tool_calls if tool_calls else None,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            model=response.model,
            finish_reason=response.stop_reason or "",
        )

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamChunk]:
        """Stream a chat completion response from Anthropic."""
        client = self._get_client()

        system_msg = ""
        conv_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg.get("content", "")
            else:
                conv_messages.append(self._convert_message(msg))

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": conv_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_msg:
            kwargs["system"] = system_msg
        if tools:
            kwargs["tools"] = self._convert_tools(tools)

        try:
            async with client.messages.stream(**kwargs) as stream:
                accumulated_tool_calls: dict[str, dict[str, Any]] = {}
                current_tool_id = ""
                current_tool_name = ""
                current_tool_args = ""
                input_tokens = 0
                output_tokens = 0

                async for event in stream:
                    if hasattr(event, "type"):
                        if event.type == "message_start":
                            if hasattr(event, "message") and hasattr(event.message, "usage"):
                                input_tokens = event.message.usage.input_tokens

                        elif event.type == "content_block_start":
                            block = event.content_block
                            if hasattr(block, "type") and block.type == "tool_use":
                                current_tool_id = block.id
                                current_tool_name = block.name
                                current_tool_args = ""

                        elif event.type == "content_block_delta":
                            delta = event.delta
                            if hasattr(delta, "type"):
                                if delta.type == "text_delta":
                                    yield StreamChunk(content=delta.text)
                                elif delta.type == "input_json_delta":
                                    current_tool_args += delta.partial_json

                        elif event.type == "content_block_stop":
                            if current_tool_id:
                                try:
                                    args = json.loads(current_tool_args) if current_tool_args else {}
                                except json.JSONDecodeError:
                                    args = {}
                                accumulated_tool_calls[current_tool_id] = {
                                    "id": current_tool_id,
                                    "name": current_tool_name,
                                    "arguments": json.dumps(args),
                                }
                                current_tool_id = ""

                        elif event.type == "message_delta":
                            if hasattr(event, "usage"):
                                output_tokens = event.usage.output_tokens
                            finish_reason = getattr(event.delta, "stop_reason", None)
                            if finish_reason:
                                tool_calls_final = (
                                    list(accumulated_tool_calls.values())
                                    if accumulated_tool_calls
                                    else None
                                )
                                yield StreamChunk(
                                    finish_reason=finish_reason,
                                    tool_calls_delta=tool_calls_final,
                                    input_tokens=input_tokens,
                                    output_tokens=output_tokens,
                                )
        except Exception as e:
            yield StreamChunk(content=f"\n\n[Error: {str(e)}]", finish_reason="error")

    def _convert_message(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Convert from OpenAI format to Anthropic format."""
        role = msg["role"]
        content = msg.get("content", "")

        if role == "tool":
            # Anthropic uses tool_result blocks
            return {
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": msg.get("tool_call_id", ""),
                    "content": content,
                }],
            }
        elif role == "assistant" and msg.get("tool_calls"):
            # Convert tool calls to Anthropic format
            blocks = []
            if content:
                blocks.append({"type": "text", "text": content})
            for tc in msg["tool_calls"]:
                func = tc.get("function", tc)
                args = func.get("arguments", "{}")
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {}
                blocks.append({
                    "type": "tool_use",
                    "id": tc.get("id", ""),
                    "name": func.get("name", ""),
                    "input": args,
                })
            return {"role": "assistant", "content": blocks}
        else:
            return {"role": role, "content": content}

    def _convert_tools(self, tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Convert OpenAI tool format to Anthropic tool format."""
        anthropic_tools = []
        for tool in tools:
            func = tool.get("function", {})
            anthropic_tools.append({
                "name": func.get("name", ""),
                "description": func.get("description", ""),
                "input_schema": func.get("parameters", {}),
            })
        return anthropic_tools
