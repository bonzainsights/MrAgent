"""Markdown rendering utilities for terminal output."""

from __future__ import annotations

from rich.console import Console
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.panel import Panel
from rich.text import Text


def render_markdown(text: str, console: Console | None = None) -> None:
    """Render markdown text to the terminal using Rich."""
    c = console or Console()
    md = Markdown(text)
    c.print(md)


def render_code(code: str, language: str = "python", console: Console | None = None) -> None:
    """Render syntax-highlighted code block."""
    c = console or Console()
    syntax = Syntax(code, language, theme="monokai", line_numbers=True, word_wrap=True)
    c.print(syntax)


def render_diff(diff_text: str, console: Console | None = None) -> None:
    """Render a diff with color highlighting."""
    c = console or Console()
    syntax = Syntax(diff_text, "diff", theme="monokai", word_wrap=True)
    c.print(syntax)


def render_panel(
    content: str,
    title: str = "",
    style: str = "blue",
    console: Console | None = None,
) -> None:
    """Render content inside a bordered panel."""
    c = console or Console()
    panel = Panel(
        Markdown(content) if "```" in content or "#" in content else Text(content),
        title=title,
        border_style=style,
        padding=(0, 1),
    )
    c.print(panel)
