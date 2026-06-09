"""Arrow-key interactive menus using prompt_toolkit."""

from __future__ import annotations

import os
import shutil
import sys
from typing import Any

from prompt_toolkit import Application
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import Layout, HSplit, Window, FormattedTextControl
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style as PTStyle

from rich.console import Console

from mragent.tui.theme import COLORS, ICONS


# ── Styles ──────────────────────────────────────────────────────────────────

MENU_STYLE = PTStyle.from_dict({
    "selected": f"bold {COLORS['primary_light']}",
    "unselected": COLORS["text_dim"],
    "header": f"bold {COLORS['secondary']}",
    "hint": f"italic {COLORS['muted']}",
    "status-ok": f"bold {COLORS['success']}",
    "status-no": f"bold {COLORS['error']}",
    "detail": COLORS["muted"],
})


class MenuItem:
    """Represents a menu option."""

    def __init__(
        self,
        label: str,
        value: Any = None,
        detail: str = "",
        status: str = "",
        status_ok: bool = True,
        enabled: bool = True,
    ):
        self.label = label
        self.value = value if value is not None else label
        self.detail = detail
        self.status = status
        self.status_ok = status_ok
        self.enabled = enabled


async def arrow_select(
    title: str,
    items: list[MenuItem],
    hint: str = "↑↓ Navigate  ⏎ Select  q Quit",
) -> Any | None:
    """Display an arrow-key navigable selection menu.

    Returns the selected MenuItem's value, or None if cancelled.
    """
    if not items:
        return None

    selected_index = 0
    result: list[Any | None] = [None]
    scroll_offset = 0

    # Calculate visible window size based on terminal height
    # Reserve lines for: header (2), hint (2), scroll indicators (2), padding (1)
    term_rows = shutil.get_terminal_size((80, 24)).lines
    max_visible = max(5, term_rows - 7)  # At least 5 items visible

    # Find first enabled item
    for i, item in enumerate(items):
        if item.enabled:
            selected_index = i
            break

    def _adjust_scroll():
        """Keep selected_index visible within the scroll window."""
        nonlocal scroll_offset
        if selected_index < scroll_offset:
            scroll_offset = selected_index
        elif selected_index >= scroll_offset + max_visible:
            scroll_offset = selected_index - max_visible + 1

    _adjust_scroll()

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def move_up(event):
        nonlocal selected_index
        idx = selected_index - 1
        while idx >= 0:
            if items[idx].enabled:
                selected_index = idx
                _adjust_scroll()
                break
            idx -= 1

    @kb.add("down")
    @kb.add("j")
    def move_down(event):
        nonlocal selected_index
        idx = selected_index + 1
        while idx < len(items):
            if items[idx].enabled:
                selected_index = idx
                _adjust_scroll()
                break
            idx += 1

    @kb.add("pageup")
    def page_up(event):
        nonlocal selected_index
        target = max(0, selected_index - max_visible)
        # Find nearest enabled item at or after target
        idx = target
        while idx < selected_index:
            if items[idx].enabled:
                selected_index = idx
                _adjust_scroll()
                return
            idx += 1

    @kb.add("pagedown")
    def page_down(event):
        nonlocal selected_index
        target = min(len(items) - 1, selected_index + max_visible)
        # Find nearest enabled item at or before target
        idx = target
        while idx > selected_index:
            if items[idx].enabled:
                selected_index = idx
                _adjust_scroll()
                return
            idx -= 1

    @kb.add("home")
    @kb.add("g")
    def go_top(event):
        nonlocal selected_index
        for i, item in enumerate(items):
            if item.enabled:
                selected_index = i
                _adjust_scroll()
                break

    @kb.add("end")
    @kb.add("G")
    def go_bottom(event):
        nonlocal selected_index
        for i in range(len(items) - 1, -1, -1):
            if items[i].enabled:
                selected_index = i
                _adjust_scroll()
                break

    @kb.add("enter")
    def select(event):
        if items[selected_index].enabled:
            result[0] = items[selected_index].value
            event.app.exit()

    @kb.add("q")
    @kb.add("escape")
    def quit(event):
        result[0] = None
        event.app.exit()

    def get_formatted_text() -> FormattedText:
        lines: list[tuple[str, str]] = []
        total = len(items)
        visible_end = min(scroll_offset + max_visible, total)

        # Header with item count
        lines.append(("class:header", f"  {title}"))
        lines.append(("class:detail", f"  ({selected_index + 1}/{total})\n"))
        lines.append(("", "\n"))

        # Scroll-up indicator
        if scroll_offset > 0:
            lines.append(("class:hint", f"    ▲ {scroll_offset} more above\n"))

        # Render only visible items
        for i in range(scroll_offset, visible_end):
            item = items[i]
            is_selected = i == selected_index
            prefix = f"  {ICONS['arrow_right']} " if is_selected else "    "

            if not item.enabled:
                style = "class:unselected"
            elif is_selected:
                style = "class:selected"
            else:
                style = "class:unselected"

            line = f"{prefix}{item.label}"
            lines.append((style, line))

            # Detail (right-aligned info)
            if item.detail:
                lines.append(("class:detail", f"  {item.detail}"))

            # Status indicator
            if item.status:
                status_style = "class:status-ok" if item.status_ok else "class:status-no"
                icon = ICONS["check"] if item.status_ok else ICONS["cross"]
                lines.append((status_style, f"  {icon} {item.status}"))

            lines.append(("", "\n"))

        # Scroll-down indicator
        remaining_below = total - visible_end
        if remaining_below > 0:
            lines.append(("class:hint", f"    ▼ {remaining_below} more below\n"))

        lines.append(("", "\n"))
        lines.append(("class:hint", f"  {hint}\n"))

        return FormattedText(lines)

    control = FormattedTextControl(get_formatted_text)
    window = Window(content=control, always_hide_cursor=True)

    layout = Layout(HSplit([window]))

    app: Application[None] = Application(
        layout=layout,
        key_bindings=kb,
        style=MENU_STYLE,
        full_screen=False,
        mouse_support=False,
    )

    await app.run_async()
    return result[0]


async def arrow_select_simple(
    title: str,
    options: list[str],
    hint: str = "↑↓ Navigate  ⏎ Select  q Quit",
) -> str | None:
    """Simplified arrow-key menu for a list of string options."""
    items = [MenuItem(label=opt, value=opt) for opt in options]
    return await arrow_select(title, items, hint)


def confirm_prompt(message: str, default: bool = False) -> bool:
    """Simple yes/no confirmation prompt."""
    console = Console()
    suffix = "[Y/n]" if default else "[y/N]"
    console.print(f"  {message} {suffix} ", end="")

    try:
        answer = input().strip().lower()
        if not answer:
            return default
        return answer in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        console.print()
        return False


def confirm_action_prompt(action: str, detail: str = "") -> str:
    """Show action confirmation with multiple options.

    Returns: 'y' (allow once), 'a' (always), 'n' (deny), 's' (skip)
    """
    console = Console()
    console.print()
    console.print(f"  [bold yellow]{ICONS['warning']} MrAgent wants to:[/] {action}")
    if detail:
        console.print(f"  [dim]{detail}[/]")
    console.print(
        "  [dim][[/][green]Y[/][dim]] Allow once  "
        "[[/][blue]A[/][dim]] Always  "
        "[[/][red]N[/][dim]] Deny  "
        "[[/][yellow]S[/][dim]] Skip[/]  ",
        end="",
    )

    try:
        answer = input().strip().lower()
        if answer in ("y", "a", "n", "s"):
            return answer
        return "n"  # Default to deny
    except (EOFError, KeyboardInterrupt):
        console.print()
        return "n"
