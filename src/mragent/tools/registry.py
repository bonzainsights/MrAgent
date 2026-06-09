"""Tool registry — manages all available tools and provides schemas for LLM."""

from __future__ import annotations

from typing import Any

from mragent.tools.base import Tool, ToolResult


class ToolRegistry:
    """Registry of all available agent tools."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool."""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        """Get a tool by name."""
        return self._tools.get(name)

    def get_all(self) -> list[Tool]:
        """Get all registered tools."""
        return list(self._tools.values())

    def get_schemas(self) -> list[dict[str, Any]]:
        """Get OpenAI function calling schemas for all tools."""
        return [tool.get_schema() for tool in self._tools.values()]

    def get_names(self) -> list[str]:
        """Get all tool names."""
        return list(self._tools.keys())

    async def execute(self, name: str, **kwargs: Any) -> ToolResult:
        """Execute a tool by name."""
        tool = self.get(name)
        if not tool:
            return ToolResult(error=f"Unknown tool: {name}", success=False)
        try:
            return await tool.execute(**kwargs)
        except Exception as e:
            return ToolResult(error=f"Tool '{name}' failed: {str(e)}", success=False)


def create_default_registry() -> ToolRegistry:
    """Create a registry with all default tools."""
    registry = ToolRegistry()

    # Import and register all tools
    from mragent.tools.file_tools import (
        ReadFileTool,
        WriteFileTool,
        EditFileTool,
        ListDirTool,
    )
    from mragent.tools.shell_tools import RunCommandTool
    from mragent.tools.search_tools import GrepTool, GlobTool
    from mragent.tools.web_search import WebSearchTool, FetchURLTool

    registry.register(ReadFileTool())
    registry.register(WriteFileTool())
    registry.register(EditFileTool())
    registry.register(ListDirTool())
    registry.register(RunCommandTool())
    registry.register(GrepTool())
    registry.register(GlobTool())

    # Web tools — always available (uses httpx, no optional deps)
    registry.register(WebSearchTool())
    registry.register(FetchURLTool())

    # Git tools (only if in a git repo)
    try:
        from mragent.tools.git_tools import GitStatusTool, GitDiffTool
        registry.register(GitStatusTool())
        registry.register(GitDiffTool())
    except ImportError:
        pass

    # Browser tools — optional Playwright-based (for JS-heavy pages)
    try:
        from mragent.tools.browser_tools import BrowseURLTool
        registry.register(BrowseURLTool())
    except ImportError:
        pass

    return registry

