"""Rich-powered output rendering for MrAgent."""

from __future__ import annotations

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.live import Live
from rich.spinner import Spinner

from mragent.tui.theme import MRAGENT_THEME, ICONS, COLORS, get_banner
from mragent.utils.tokens import TokenUsage


class Output:
    """Handles all terminal output rendering with Rich."""

    def __init__(self) -> None:
        self.console = Console(theme=MRAGENT_THEME, highlight=False)

    # ── Banners & Headers ───────────────────────────────────────────────

    def welcome(self, version: str) -> None:
        """Show welcome banner."""
        banner_text = get_banner(version)
        self.console.print(banner_text, style="agent")

    def status_bar(
        self, provider: str, model: str, usage: TokenUsage | None = None
    ) -> None:
        """Render the status bar showing provider, model, and token usage."""
        parts = []
        parts.append(f"[status.provider]Provider: {provider}[/]")
        parts.append(f"[status.model]Model: {model}[/]")
        if usage:
            parts.append(f"[status.tokens]Tokens: {usage.format_usage()}[/]")

        text = " │ ".join(parts)
        panel = Panel(
            text,
            border_style="border",
            padding=(0, 1),
        )
        self.console.print(panel)

    def divider(self, label: str = "") -> None:
        """Print a horizontal divider."""
        if label:
            self.console.print(Rule(label, style="border"))
        else:
            self.console.print(Rule(style="border"))

    # ── Messages ────────────────────────────────────────────────────────

    def user_prompt(self) -> None:
        """Print the user prompt indicator."""
        self.console.print(f"\n[user.label]You {ICONS['user']}[/] ", end="")

    def agent_message(self, content: str) -> None:
        """Render an agent response (markdown)."""
        self.console.print()
        self.console.print(
            f"[agent.label]{ICONS['agent']} Agent:[/]",
        )
        md = Markdown(content)
        self.console.print(md)

    def agent_stream_start(self) -> None:
        """Print agent label before streaming."""
        self.console.print()
        self.console.print(f"[agent.label]{ICONS['agent']} Agent:[/]")

    def agent_stream_chunk(self, text: str) -> None:
        """Print a chunk of streamed response."""
        self.console.print(text, end="", highlight=False)

    def agent_stream_end(self) -> None:
        """Finish streamed response."""
        self.console.print()

    # ── Tool Output ─────────────────────────────────────────────────────

    def tool_start(self, name: str, description: str = "") -> None:
        """Show tool execution start."""
        icon = self._tool_icon(name)
        desc = f" {description}" if description else ""
        self.console.print(f"  [tool]{icon} {name}[/][dim]{desc}[/]")

    def tool_result(self, name: str, result: str, success: bool = True) -> None:
        """Show tool execution result."""
        style = "tool.success" if success else "tool.error"
        icon = ICONS["success"] if success else ICONS["error"]
        self.console.print(f"     [{style}]{icon} {result}[/]")

    def tool_file(self, action: str, path: str, detail: str = "") -> None:
        """Show file operation."""
        icons = {
            "read": ICONS["file_read"],
            "write": ICONS["file_write"],
            "create": ICONS["file_create"],
            "edit": ICONS["file_write"],
            "delete": ICONS["file_delete"],
        }
        icon = icons.get(action, ICONS["tool"])
        extra = f" ({detail})" if detail else ""
        self.console.print(f"  [tool]{icon} {action.title()}:[/] [tool.file]{path}[/][dim]{extra}[/]")

    def tool_shell(self, command: str) -> None:
        """Show shell command execution."""
        self.console.print(f"  [tool]{ICONS['shell']} Running:[/] [dim]{command}[/]")

    def tool_shell_output(self, output: str, truncate: int = 500) -> None:
        """Show shell command output (truncated)."""
        if len(output) > truncate:
            output = output[:truncate] + f"\n... ({len(output) - truncate} more chars)"
        self.console.print(f"[dim]{output}[/]")

    # ── Confirmations ───────────────────────────────────────────────────

    def confirm_action(self, action: str, detail: str = "") -> None:
        """Display a confirmation prompt (rendering only, input handled separately)."""
        self.console.print()
        self.console.print(f"  [warning]{ICONS['warning']} MrAgent wants to: {action}[/]")
        if detail:
            self.console.print(f"  [dim]{detail}[/]")
        self.console.print(
            "  [dim][[/][success]Y[/][dim]] Allow once  "
            "[[/][info]A[/][dim]] Always  "
            "[[/][error]N[/][dim]] Deny  "
            "[[/][warning]S[/][dim]] Skip[/]"
        )

    # ── Token Usage Footer ──────────────────────────────────────────────

    def token_footer(self, usage: TokenUsage) -> None:
        """Show token usage footer after a response."""
        self.console.print()
        self.divider(f" {usage.format_usage()} ")

    # ── Errors & Info ───────────────────────────────────────────────────

    def error(self, message: str) -> None:
        """Show error message."""
        self.console.print(f"\n[error]{ICONS['error']} {message}[/]")

    def warning(self, message: str) -> None:
        """Show warning message."""
        self.console.print(f"\n[warning]{ICONS['warning']} {message}[/]")

    def info(self, message: str) -> None:
        """Show info message."""
        self.console.print(f"\n[info]{ICONS['info']} {message}[/]")

    def success(self, message: str) -> None:
        """Show success message."""
        self.console.print(f"\n[success]{ICONS['success']} {message}[/]")

    def hint(self, message: str) -> None:
        """Show a subtle hint."""
        self.console.print(f"[dim]  {message}[/]")

    # ── Tables ──────────────────────────────────────────────────────────

    def table(self, title: str, columns: list[str], rows: list[list[str]]) -> None:
        """Render a styled table."""
        table = Table(title=title, border_style="border", show_lines=False)
        for col in columns:
            table.add_column(col, style="dim")
        for row in rows:
            table.add_row(*row)
        self.console.print(table)

    # ── Helpers ─────────────────────────────────────────────────────────

    def _tool_icon(self, tool_name: str) -> str:
        """Get icon for a tool by name."""
        if "file" in tool_name or "read" in tool_name or "write" in tool_name:
            return ICONS["file_read"]
        elif "shell" in tool_name or "command" in tool_name or "exec" in tool_name:
            return ICONS["shell"]
        elif "grep" in tool_name or "search" in tool_name or "glob" in tool_name:
            return ICONS["search"]
        elif "git" in tool_name:
            return ICONS["git"]
        elif "browse" in tool_name or "web" in tool_name:
            return ICONS["browse"]
        return ICONS["tool"]

    def print(self, *args, **kwargs) -> None:
        """Proxy to Rich console.print."""
        self.console.print(*args, **kwargs)
