"""SQLite-based chat history store."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from mragent.config.defaults import HISTORY_DB


class ChatStore:
    """SQLite-backed chat history store."""

    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or HISTORY_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
        return self._conn

    def _init_db(self) -> None:
        """Create tables if they don't exist."""
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                provider TEXT DEFAULT '',
                model TEXT DEFAULT '',
                project_path TEXT DEFAULT '',
                total_input_tokens INTEGER DEFAULT 0,
                total_output_tokens INTEGER DEFAULT 0,
                total_cost REAL DEFAULT 0.0
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT DEFAULT '',
                tool_calls TEXT DEFAULT '',
                tool_call_id TEXT DEFAULT '',
                tokens INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_updated ON sessions(updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_sessions_project ON sessions(project_path);
            CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
        """)
        conn.commit()

    # ── Session Management ──────────────────────────────────────────────

    def create_session(
        self, provider: str = "", model: str = "", project_path: str = ""
    ) -> str:
        """Create a new chat session. Returns session ID."""
        session_id = str(uuid4())[:8]
        now = datetime.now().isoformat()
        conn = self._get_conn()
        conn.execute(
            "INSERT INTO sessions (id, created_at, updated_at, provider, model, project_path) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (session_id, now, now, provider, model, project_path),
        )
        conn.commit()
        return session_id

    def update_session_title(self, session_id: str, title: str) -> None:
        """Set the title for a session (auto-generated from first message)."""
        conn = self._get_conn()
        conn.execute(
            "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
            (title[:100], datetime.now().isoformat(), session_id),
        )
        conn.commit()

    def update_session_usage(
        self, session_id: str, input_tokens: int, output_tokens: int, cost: float
    ) -> None:
        """Update token usage for a session."""
        conn = self._get_conn()
        conn.execute(
            "UPDATE sessions SET "
            "total_input_tokens = total_input_tokens + ?, "
            "total_output_tokens = total_output_tokens + ?, "
            "total_cost = total_cost + ?, "
            "updated_at = ? "
            "WHERE id = ?",
            (input_tokens, output_tokens, cost, datetime.now().isoformat(), session_id),
        )
        conn.commit()

    def list_sessions(
        self, limit: int = 20, project_path: str = ""
    ) -> list[dict[str, Any]]:
        """List recent sessions, optionally filtered by project."""
        conn = self._get_conn()
        if project_path:
            rows = conn.execute(
                "SELECT * FROM sessions WHERE project_path = ? ORDER BY updated_at DESC LIMIT ?",
                (project_path, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM sessions ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        """Get a session by ID."""
        conn = self._get_conn()
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None

    def delete_session(self, session_id: str) -> None:
        """Delete a session and all its messages."""
        conn = self._get_conn()
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        conn.commit()

    # ── Message Management ──────────────────────────────────────────────

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str = "",
        tool_calls: str = "",
        tool_call_id: str = "",
        tokens: int = 0,
    ) -> None:
        """Add a message to a session."""
        conn = self._get_conn()
        now = datetime.now().isoformat()
        conn.execute(
            "INSERT INTO messages (session_id, role, content, tool_calls, tool_call_id, tokens, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session_id, role, content, tool_calls, tool_call_id, tokens, now),
        )
        # Update session timestamp
        conn.execute(
            "UPDATE sessions SET updated_at = ? WHERE id = ?",
            (now, session_id),
        )
        conn.commit()

    def get_messages(self, session_id: str) -> list[dict[str, Any]]:
        """Get all messages for a session, ordered by creation time."""
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def search_messages(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Full-text search across all messages."""
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT m.*, s.title as session_title, s.provider, s.model "
            "FROM messages m JOIN sessions s ON m.session_id = s.id "
            "WHERE m.content LIKE ? "
            "ORDER BY m.created_at DESC LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
        return [dict(row) for row in rows]

    # ── Export ──────────────────────────────────────────────────────────

    def export_session_markdown(self, session_id: str) -> str:
        """Export a session as a Markdown document."""
        session = self.get_session(session_id)
        if not session:
            return ""

        messages = self.get_messages(session_id)

        lines = [
            f"# Chat: {session.get('title', 'Untitled')}",
            f"",
            f"- **Date**: {session.get('created_at', '')}",
            f"- **Provider**: {session.get('provider', '')}",
            f"- **Model**: {session.get('model', '')}",
            f"- **Tokens**: IN {session.get('total_input_tokens', 0)} / OUT {session.get('total_output_tokens', 0)}",
            f"- **Cost**: ${session.get('total_cost', 0):.4f}",
            f"",
            "---",
            "",
        ]

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user":
                lines.append(f"## 👤 User\n\n{content}\n")
            elif role == "assistant":
                lines.append(f"## 🤖 Assistant\n\n{content}\n")
            elif role == "tool":
                lines.append(f"### 🔧 Tool Result\n\n```\n{content[:500]}\n```\n")

        return "\n".join(lines)

    def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
