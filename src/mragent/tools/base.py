"""Base tool interface and result types."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolResult:
    """Result of a tool execution."""

    content: str = ""
    error: str = ""
    success: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        """Serialize result for LLM context."""
        if self.error:
            return json.dumps({"error": self.error})
        return self.content if self.content else json.dumps({"status": "ok"})

    def to_dict(self) -> dict[str, Any]:
        return {
            "content": self.content,
            "error": self.error,
            "success": self.success,
            "metadata": self.metadata,
        }


class Tool(ABC):
    """Abstract base class for agent tools."""

    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {}
    requires_confirmation: bool = False

    def get_schema(self) -> dict[str, Any]:
        """Get the OpenAI function calling schema for this tool."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    @abstractmethod
    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool with given arguments."""
        ...
