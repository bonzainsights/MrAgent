"""System information and environment detection utilities."""

from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path


def get_system_info() -> dict[str, str]:
    """Gather system information for context."""
    return {
        "os": platform.system(),
        "os_version": platform.version(),
        "arch": platform.machine(),
        "python_version": platform.python_version(),
        "shell": os.environ.get("SHELL", "unknown"),
        "cwd": os.getcwd(),
        "home": str(Path.home()),
        "user": os.environ.get("USER", os.environ.get("USERNAME", "unknown")),
    }


def check_command_exists(cmd: str) -> bool:
    """Check if a command exists in PATH."""
    return shutil.which(cmd) is not None


def check_ollama_running() -> bool:
    """Check if Ollama is running locally."""
    try:
        import httpx
        resp = httpx.get("http://localhost:11434/api/version", timeout=2.0)
        return resp.status_code == 200
    except Exception:
        return False


def check_git_repo(path: str | Path | None = None) -> bool:
    """Check if the given path (or cwd) is inside a git repo."""
    try:
        import git
        git.Repo(path or os.getcwd(), search_parent_directories=True)
        return True
    except Exception:
        return False


def get_git_root(path: str | Path | None = None) -> Path | None:
    """Get the root directory of the git repo."""
    try:
        import git
        repo = git.Repo(path or os.getcwd(), search_parent_directories=True)
        return Path(repo.working_tree_dir)
    except Exception:
        return None


def check_browser_available() -> bool:
    """Check if Playwright browser tools are available."""
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def get_terminal_size() -> tuple[int, int]:
    """Get terminal dimensions (columns, rows)."""
    size = shutil.get_terminal_size(fallback=(80, 24))
    return size.columns, size.lines
