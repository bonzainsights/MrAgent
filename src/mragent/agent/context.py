"""Context management — AGENT.md loading and system prompt assembly."""

from __future__ import annotations

import os
from pathlib import Path

from mragent.config.defaults import DEFAULT_SYSTEM_PROMPT


class ContextManager:
    """Manages context for the agent — system prompt, AGENT.md, project info."""

    def __init__(self, cwd: str = "", agent_md_filename: str = "AGENT.md"):
        self.cwd = cwd or os.getcwd()
        self.agent_md_filename = agent_md_filename
        self._agent_md_content: str = ""
        self._load_agent_md()

    def _load_agent_md(self) -> None:
        """Load AGENT.md from project root (searches up from cwd)."""
        current = Path(self.cwd)
        for _ in range(10):  # Search up to 10 levels
            agent_file = current / self.agent_md_filename
            if agent_file.exists():
                try:
                    self._agent_md_content = agent_file.read_text()
                except Exception:
                    pass
                break
            parent = current.parent
            if parent == current:
                break
            current = parent

    def get_system_prompt(self, custom_prompt: str = "") -> str:
        """Build the complete system prompt with context."""
        base = custom_prompt or DEFAULT_SYSTEM_PROMPT

        agent_md = self._agent_md_content or "(No AGENT.md found in project)"

        return base.format(
            cwd=self.cwd,
            agent_md=agent_md,
        )

    @property
    def agent_md(self) -> str:
        """Get the AGENT.md content."""
        return self._agent_md_content

    def reload(self) -> None:
        """Reload AGENT.md (e.g., after file changes)."""
        self._load_agent_md()
