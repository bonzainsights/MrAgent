"""Conversation memory management — context window tracking and compaction."""

from __future__ import annotations

from typing import Any

from mragent.utils.tokens import count_tokens_approximate


class ConversationMemory:
    """Manages the conversation message history with context window awareness."""

    def __init__(self, context_window: int = 128000):
        self.context_window = context_window
        self._messages: list[dict[str, Any]] = []
        self._system_prompt: str = ""

    def set_system_prompt(self, prompt: str) -> None:
        """Set the system prompt."""
        self._system_prompt = prompt

    def add_message(self, role: str, content: str | None = None, **kwargs: Any) -> None:
        """Add a message to the conversation."""
        msg: dict[str, Any] = {"role": role}
        if content is not None:
            msg["content"] = content
        msg.update(kwargs)
        self._messages.append(msg)

    def get_messages(self) -> list[dict[str, Any]]:
        """Get all messages including system prompt."""
        messages = []
        if self._system_prompt:
            messages.append({"role": "system", "content": self._system_prompt})
        messages.extend(self._messages)
        return messages

    def get_messages_for_api(self) -> list[dict[str, Any]]:
        """Get messages formatted for the LLM API."""
        return self.get_messages()

    def estimate_tokens(self) -> int:
        """Estimate the total tokens in the conversation."""
        total = 0
        for msg in self.get_messages():
            content = msg.get("content", "")
            if content:
                total += count_tokens_approximate(content)
            # Tool calls add overhead
            if msg.get("tool_calls"):
                total += 100  # Rough estimate per tool call
        return total

    @property
    def context_usage_pct(self) -> float:
        """What percentage of the context window is used."""
        if self.context_window <= 0:
            return 0.0
        return (self.estimate_tokens() / self.context_window) * 100

    def needs_compaction(self, threshold: float = 80.0) -> bool:
        """Check if the conversation needs compaction."""
        return self.context_usage_pct >= threshold

    async def compact(self, provider, model: str, keep_recent: int = 10) -> None:
        """Summarize old messages to free up context space.

        Args:
            provider: The LLM provider to use for summarization.
            model: The model to use.
            keep_recent: Number of recent messages to keep intact.
        """
        if len(self._messages) <= keep_recent:
            return

        old_messages = self._messages[:-keep_recent]
        recent_messages = self._messages[-keep_recent:]

        # Build summarization request
        summary_messages = [
            {
                "role": "system",
                "content": (
                    "Summarize the following conversation concisely. "
                    "Focus on: key decisions made, files modified, commands run, "
                    "and important context. Be brief but complete."
                ),
            },
            *old_messages,
        ]

        try:
            response = await provider.chat(
                messages=summary_messages,
                model=model,
                temperature=0.1,
                max_tokens=2000,
            )

            summary = response.content or "Previous conversation context."

            # Replace old messages with summary
            self._messages = [
                {"role": "system", "content": f"[Conversation Summary]\n{summary}"},
                *recent_messages,
            ]
        except Exception:
            # If summarization fails, just trim
            self._messages = recent_messages

    def clear(self) -> None:
        """Clear all messages (keep system prompt)."""
        self._messages = []

    @property
    def message_count(self) -> int:
        return len(self._messages)

    def get_last_assistant_message(self) -> str:
        """Get the last assistant message content."""
        for msg in reversed(self._messages):
            if msg["role"] == "assistant" and msg.get("content"):
                return msg["content"]
        return ""

    def to_export_format(self) -> list[dict[str, Any]]:
        """Export messages in a serializable format."""
        return [
            {
                "role": msg.get("role", ""),
                "content": msg.get("content", ""),
                "tool_calls": str(msg.get("tool_calls", "")),
            }
            for msg in self._messages
        ]
