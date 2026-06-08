"""Loading spinner and progress animations."""

from __future__ import annotations

import threading
import time
import sys

from rich.console import Console
from rich.spinner import Spinner
from rich.live import Live

from mragent.tui.theme import COLORS, ICONS


class ThinkingSpinner:
    """Animated spinner shown while the agent is thinking."""

    def __init__(self, message: str = "Thinking...", console: Console | None = None):
        self.message = message
        self.console = console or Console()
        self._live: Live | None = None

    def __enter__(self) -> "ThinkingSpinner":
        self.start()
        return self

    def __exit__(self, *args) -> None:
        self.stop()

    def start(self) -> None:
        """Start the spinner."""
        spinner = Spinner("dots", text=f"[dim]{self.message}[/]", style=f"{COLORS['primary_light']}")
        self._live = Live(spinner, console=self.console, refresh_per_second=10, transient=True)
        self._live.start()

    def stop(self) -> None:
        """Stop the spinner."""
        if self._live:
            self._live.stop()
            self._live = None

    def update(self, message: str) -> None:
        """Update the spinner message."""
        self.message = message
        if self._live:
            spinner = Spinner("dots", text=f"[dim]{message}[/]", style=f"{COLORS['primary_light']}")
            self._live.update(spinner)


class ProgressDots:
    """Simple animated dots for inline progress indication."""

    def __init__(self) -> None:
        self._running = False
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._animate, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
        sys.stdout.write("\r" + " " * 20 + "\r")
        sys.stdout.flush()

    def _animate(self) -> None:
        chars = ICONS["spinner"]
        i = 0
        while self._running:
            sys.stdout.write(f"\r  {chars[i % len(chars)]} ")
            sys.stdout.flush()
            i += 1
            time.sleep(0.08)
