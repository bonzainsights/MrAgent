"""Interactive input handling with prompt_toolkit."""

from __future__ import annotations

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.styles import Style as PTStyle

from mragent.config.defaults import APP_DIR
from mragent.tui.theme import COLORS, ICONS


# Slash commands available
SLASH_COMMANDS = [
    "/help",
    "/provider",
    "/model",
    "/keys",
    "/history",
    "/resume",
    "/cost",
    "/cron",
    "/export",
    "/compact",
    "/clear",
    "/quit",
    "/exit",
]

INPUT_STYLE = PTStyle.from_dict({
    "prompt": f"bold {COLORS['secondary']}",
    "": COLORS["text"],
})


class InputHandler:
    """Manages user input with history, completion, and multi-line support."""

    def __init__(self) -> None:
        history_file = APP_DIR / "input_history"
        history_file.parent.mkdir(parents=True, exist_ok=True)

        self._completer = WordCompleter(
            SLASH_COMMANDS,
            sentence=True,  # Complete whole words
        )

        # Key bindings for multi-line input
        self._kb = KeyBindings()

        @self._kb.add(Keys.Enter)
        def handle_enter(event):
            """Submit on Enter, unless Shift+Enter for newline."""
            buf = event.current_buffer
            text = buf.text

            # If empty, submit
            if not text.strip():
                buf.validate_and_handle()
                return

            # Submit
            buf.validate_and_handle()

        @self._kb.add(Keys.Escape, Keys.Enter)
        def handle_newline(event):
            """Insert newline on Escape+Enter (Alt+Enter)."""
            event.current_buffer.insert_text("\n")

        self._session = PromptSession(
            history=FileHistory(str(history_file)),
            auto_suggest=AutoSuggestFromHistory(),
            completer=self._completer,
            style=INPUT_STYLE,
            key_bindings=self._kb,
            multiline=False,
            enable_history_search=True,
        )

    async def get_input(self, prompt_text: str = "") -> str | None:
        """Get user input. Returns None on EOF/Ctrl+D."""
        prompt = prompt_text or f"You {ICONS['user']} "
        try:
            text = await self._session.prompt_async(
                [("class:prompt", prompt)],
            )
            return text.strip() if text else None
        except (EOFError, KeyboardInterrupt):
            return None

    async def get_multiline_input(self, prompt_text: str = "") -> str | None:
        """Get multi-line input (Escape+Enter for newlines, Enter to submit)."""
        prompt = prompt_text or f"You {ICONS['user']} "
        try:
            text = await self._session.prompt_async(
                [("class:prompt", prompt)],
                multiline=True,
            )
            return text.strip() if text else None
        except (EOFError, KeyboardInterrupt):
            return None

    def parse_command(self, text: str) -> tuple[str, str]:
        """Parse slash commands. Returns (command, args) or ('', original_text)."""
        if text.startswith("/"):
            parts = text.split(maxsplit=1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            if cmd in SLASH_COMMANDS:
                return cmd, args
        return "", text
