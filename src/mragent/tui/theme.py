"""Color theme and styling for MrAgent terminal UI."""

from __future__ import annotations

from rich.theme import Theme
from rich.style import Style

# ── Color Palette ───────────────────────────────────────────────────────────

COLORS = {
    "primary": "#7C3AED",       # Violet
    "primary_light": "#A78BFA",
    "secondary": "#06B6D4",     # Cyan
    "accent": "#F59E0B",        # Amber
    "success": "#10B981",       # Emerald
    "error": "#EF4444",         # Red
    "warning": "#F59E0B",       # Amber
    "info": "#3B82F6",          # Blue
    "muted": "#6B7280",         # Gray
    "bg_dark": "#1F2937",       # Dark bg
    "text": "#F9FAFB",          # Light text
    "text_dim": "#9CA3AF",      # Dim text
    "border": "#374151",        # Border gray
}

# ── Rich Theme ──────────────────────────────────────────────────────────────

MRAGENT_THEME = Theme({
    # Agent messages
    "agent": Style(color=COLORS["primary_light"]),
    "agent.label": Style(color=COLORS["primary"], bold=True),
    "agent.thinking": Style(color=COLORS["muted"], italic=True),

    # User messages
    "user": Style(color=COLORS["text"]),
    "user.label": Style(color=COLORS["secondary"], bold=True),

    # Tool output
    "tool": Style(color=COLORS["info"]),
    "tool.name": Style(color=COLORS["accent"], bold=True),
    "tool.success": Style(color=COLORS["success"]),
    "tool.error": Style(color=COLORS["error"]),
    "tool.file": Style(color=COLORS["secondary"]),

    # Status bar
    "status": Style(color=COLORS["text_dim"]),
    "status.provider": Style(color=COLORS["accent"], bold=True),
    "status.model": Style(color=COLORS["primary_light"]),
    "status.tokens": Style(color=COLORS["muted"]),
    "status.cost": Style(color=COLORS["success"]),

    # Menu items
    "menu.selected": Style(color=COLORS["primary"], bold=True),
    "menu.item": Style(color=COLORS["text"]),
    "menu.disabled": Style(color=COLORS["muted"]),
    "menu.hint": Style(color=COLORS["text_dim"], italic=True),

    # General
    "heading": Style(color=COLORS["primary_light"], bold=True),
    "success": Style(color=COLORS["success"]),
    "error": Style(color=COLORS["error"], bold=True),
    "warning": Style(color=COLORS["warning"]),
    "info": Style(color=COLORS["info"]),
    "muted": Style(color=COLORS["muted"]),
    "dim": Style(color=COLORS["text_dim"]),
    "border": Style(color=COLORS["border"]),
})

# ── Icons / Symbols ─────────────────────────────────────────────────────────

ICONS = {
    "agent": "🤖",
    "user": "▸",
    "thinking": "💭",
    "tool": "🔧",
    "file_read": "📄",
    "file_write": "✏️",
    "file_create": "📝",
    "file_delete": "🗑️",
    "shell": "⚡",
    "search": "🔍",
    "git": "📦",
    "browse": "🌐",
    "success": "✅",
    "error": "❌",
    "warning": "⚠️",
    "info": "ℹ️",
    "arrow_right": "▸",
    "arrow_down": "▾",
    "check": "✓",
    "cross": "✗",
    "dot": "●",
    "circle": "○",
    "spinner": "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏",
    "divider": "─",
    "cost": "💰",
    "clock": "⏰",
    "pause": "⏸️",
}

# ── Box Drawing Styles ──────────────────────────────────────────────────────

BANNER = r"""
  ╔═══════════════════════════════════════════════╗
  ║                                               ║
  ║   🤖 MrAgent v{version:<30s}  ║
  ║   Your AI coding companion in the terminal    ║
  ║                                               ║
  ╚═══════════════════════════════════════════════╝
"""


def get_banner(version: str) -> str:
    """Get the welcome banner with version."""
    return BANNER.format(version=version)
