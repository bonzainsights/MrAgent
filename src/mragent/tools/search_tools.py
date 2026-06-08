"""Search tools — grep and glob for finding files and content."""

from __future__ import annotations

import asyncio
import fnmatch
import os
import re
from pathlib import Path
from typing import Any

from mragent.tools.base import Tool, ToolResult


class GrepTool(Tool):
    """Search file contents with regex or literal patterns."""

    name = "grep"
    description = (
        "Search for a pattern in files. Supports regex and literal matching. "
        "Returns matching lines with file paths and line numbers. "
        "Use this to find code patterns, function definitions, imports, etc."
    )
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "The search pattern (regex or literal text).",
            },
            "path": {
                "type": "string",
                "description": "Directory or file to search in. Defaults to current directory.",
            },
            "include": {
                "type": "string",
                "description": "Glob pattern for files to include, e.g. '*.py' or '*.js'.",
            },
            "is_regex": {
                "type": "boolean",
                "description": "If true, treat pattern as regex. Default false (literal).",
            },
            "case_insensitive": {
                "type": "boolean",
                "description": "If true, case-insensitive search. Default false.",
            },
        },
        "required": ["pattern"],
    }

    # Directories to always skip
    SKIP_DIRS = {
        ".git", "__pycache__", "node_modules", ".venv", "venv",
        ".tox", ".mypy_cache", ".pytest_cache", "dist", "build",
        ".egg-info", ".eggs",
    }

    async def execute(
        self,
        pattern: str,
        path: str = ".",
        include: str = "",
        is_regex: bool = False,
        case_insensitive: bool = False,
        **kw,
    ) -> ToolResult:
        try:
            # Try ripgrep first (much faster)
            rg_result = await self._try_ripgrep(
                pattern, path, include, is_regex, case_insensitive
            )
            if rg_result is not None:
                return rg_result

            # Fallback to Python implementation
            return await self._python_grep(
                pattern, path, include, is_regex, case_insensitive
            )
        except Exception as e:
            return ToolResult(error=str(e), success=False)

    async def _try_ripgrep(
        self, pattern: str, path: str, include: str,
        is_regex: bool, case_insensitive: bool
    ) -> ToolResult | None:
        """Try using ripgrep if available."""
        import shutil
        if not shutil.which("rg"):
            return None

        cmd_parts = ["rg", "--no-heading", "--line-number", "--max-count", "50"]
        if not is_regex:
            cmd_parts.append("--fixed-strings")
        if case_insensitive:
            cmd_parts.append("--ignore-case")
        if include:
            cmd_parts.extend(["--glob", include])

        cmd_parts.extend([pattern, path])

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd_parts,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=30)
            output = stdout.decode("utf-8", errors="replace").strip()

            if not output:
                return ToolResult(content="No matches found.")

            lines = output.split("\n")
            if len(lines) > 50:
                output = "\n".join(lines[:50]) + f"\n... ({len(lines) - 50} more matches)"

            return ToolResult(content=output)
        except (asyncio.TimeoutError, Exception):
            return None

    async def _python_grep(
        self, pattern: str, path: str, include: str,
        is_regex: bool, case_insensitive: bool
    ) -> ToolResult:
        """Python fallback for grep."""
        search_path = Path(path).expanduser().resolve()
        flags = re.IGNORECASE if case_insensitive else 0

        if is_regex:
            compiled = re.compile(pattern, flags)
        else:
            escaped = re.escape(pattern)
            compiled = re.compile(escaped, flags)

        matches: list[str] = []
        max_matches = 50

        if search_path.is_file():
            files = [search_path]
        else:
            files = list(self._walk_files(search_path, include))

        for file_path in files:
            if len(matches) >= max_matches:
                break
            try:
                content = file_path.read_text(errors="replace")
                for i, line in enumerate(content.splitlines(), 1):
                    if compiled.search(line):
                        rel = file_path.relative_to(search_path) if search_path.is_dir() else file_path
                        matches.append(f"{rel}:{i}:{line.strip()}")
                        if len(matches) >= max_matches:
                            break
            except (PermissionError, OSError):
                continue

        if not matches:
            return ToolResult(content="No matches found.")

        result = "\n".join(matches)
        if len(matches) == max_matches:
            result += "\n... (results capped at 50)"
        return ToolResult(content=result)

    def _walk_files(self, root: Path, include: str = "") -> list[Path]:
        """Walk directory tree, respecting skip patterns."""
        files = []
        for dirpath, dirnames, filenames in os.walk(root):
            # Remove skipped directories
            dirnames[:] = [d for d in dirnames if d not in self.SKIP_DIRS]

            for fname in filenames:
                if include and not fnmatch.fnmatch(fname, include):
                    continue
                # Skip binary-looking files
                if any(fname.endswith(ext) for ext in (".pyc", ".so", ".o", ".exe", ".bin", ".png", ".jpg", ".gif", ".pdf", ".zip", ".tar", ".gz")):
                    continue
                files.append(Path(dirpath) / fname)

                if len(files) > 1000:
                    return files

        return files


class GlobTool(Tool):
    """Find files matching a glob pattern."""

    name = "glob"
    description = (
        "Find files matching a glob pattern. "
        "Use this to discover project structure, find specific file types, etc."
    )
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "Glob pattern, e.g. '**/*.py', 'src/**/*.ts', '*.md'.",
            },
            "path": {
                "type": "string",
                "description": "Base directory to search from. Defaults to current directory.",
            },
        },
        "required": ["pattern"],
    }

    async def execute(self, pattern: str, path: str = ".", **kw) -> ToolResult:
        try:
            base = Path(path).expanduser().resolve()
            if not base.exists():
                return ToolResult(error=f"Path not found: {path}", success=False)

            matches = sorted(base.glob(pattern))

            # Filter out common noise
            skip_dirs = {"__pycache__", "node_modules", ".git", ".venv", "venv"}
            filtered = []
            for m in matches:
                parts = set(m.parts)
                if not parts.intersection(skip_dirs):
                    filtered.append(m)

            if not filtered:
                return ToolResult(content="No files found matching pattern.")

            # Format output
            lines = [f"Found {len(filtered)} files matching '{pattern}':\n"]
            for f in filtered[:100]:
                try:
                    rel = f.relative_to(base)
                except ValueError:
                    rel = f
                size = f.stat().st_size if f.is_file() else 0
                size_str = f" ({size // 1024}KB)" if size > 1024 else ""
                lines.append(f"  {rel}{size_str}")

            if len(filtered) > 100:
                lines.append(f"  ... ({len(filtered) - 100} more files)")

            return ToolResult(content="\n".join(lines))
        except Exception as e:
            return ToolResult(error=str(e), success=False)
