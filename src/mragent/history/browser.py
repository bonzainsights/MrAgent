"""Interactive chat history browser."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from mragent.history.store import ChatStore
from mragent.tui.menus import MenuItem, arrow_select
from mragent.tui.output import Output


class HistoryBrowser:
    """Interactive TUI for browsing chat history."""

    def __init__(self, store: ChatStore, output: Output):
        self.store = store
        self.output = output

    async def browse(self, project_path: str = "") -> str | None:
        """Show interactive history browser. Returns session ID if user wants to resume."""
        sessions = self.store.list_sessions(limit=20, project_path=project_path)

        if not sessions:
            self.output.info("No chat history found.")
            return None

        items = []
        for s in sessions:
            title = s.get("title", "Untitled") or "Untitled"
            model = s.get("model", "unknown")
            age = self._format_age(s.get("updated_at", ""))

            items.append(MenuItem(
                label=f"[{age}]  {title[:40]}",
                value=s["id"],
                detail=model,
                status=f"IN:{s.get('total_input_tokens', 0)} OUT:{s.get('total_output_tokens', 0)}",
                status_ok=True,
            ))

        selected = await arrow_select(
            "Chat History",
            items,
            hint="↑↓ Navigate  ⏎ View  r Resume  d Delete  / Search  q Back",
        )

        return selected

    def view_session(self, session_id: str) -> None:
        """Display a session's messages."""
        session = self.store.get_session(session_id)
        if not session:
            self.output.error(f"Session not found: {session_id}")
            return

        messages = self.store.get_messages(session_id)

        self.output.divider(f" {session.get('title', 'Untitled')} ")
        self.output.hint(
            f"Provider: {session.get('provider', '?')} | "
            f"Model: {session.get('model', '?')} | "
            f"Messages: {len(messages)}"
        )
        self.output.console.print()

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user" and content:
                self.output.console.print(f"[user.label]You ▸[/] {content[:200]}")
            elif role == "assistant" and content:
                self.output.agent_message(content[:500])
            elif role == "tool" and content:
                self.output.console.print(f"  [dim]🔧 Tool: {content[:100]}[/]")

        self.output.divider()

    async def search(self, query: str) -> str | None:
        """Search across all chat history."""
        results = self.store.search_messages(query, limit=20)

        if not results:
            self.output.info(f"No results found for: {query}")
            return None

        items = []
        seen_sessions: set[str] = set()
        for r in results:
            sid = r.get("session_id", "")
            if sid in seen_sessions:
                continue
            seen_sessions.add(sid)

            title = r.get("session_title", "Untitled") or "Untitled"
            snippet = r.get("content", "")[:60]

            items.append(MenuItem(
                label=f"{title[:30]} — {snippet}",
                value=sid,
                detail=r.get("model", ""),
            ))

        return await arrow_select(f"Search: {query}", items)

    @staticmethod
    def _format_age(timestamp_str: str) -> str:
        """Format a timestamp as relative age (e.g., '2h ago')."""
        try:
            ts = datetime.fromisoformat(timestamp_str)
            delta = datetime.now() - ts
            if delta < timedelta(minutes=1):
                return "just now"
            elif delta < timedelta(hours=1):
                return f"{int(delta.total_seconds() // 60)}m ago"
            elif delta < timedelta(days=1):
                return f"{int(delta.total_seconds() // 3600)}h ago"
            elif delta < timedelta(days=7):
                return f"{delta.days}d ago"
            else:
                return ts.strftime("%b %d")
        except (ValueError, TypeError):
            return "?"
