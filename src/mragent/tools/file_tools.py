"""File operation tools — read, write, edit, list directory."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from mragent.tools.base import Tool, ToolResult


class ReadFileTool(Tool):
    """Read the contents of a file."""

    name = "read_file"
    description = "Read the contents of a file. Can optionally read specific line ranges."
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute or relative path to the file to read.",
            },
            "start_line": {
                "type": "integer",
                "description": "Optional start line (1-indexed). If omitted, reads from beginning.",
            },
            "end_line": {
                "type": "integer",
                "description": "Optional end line (1-indexed, inclusive). If omitted, reads to end.",
            },
        },
        "required": ["path"],
    }

    async def execute(self, path: str, start_line: int = 0, end_line: int = 0, **kw) -> ToolResult:
        try:
            file_path = Path(path).expanduser().resolve()
            if not file_path.exists():
                return ToolResult(error=f"File not found: {path}", success=False)
            if not file_path.is_file():
                return ToolResult(error=f"Not a file: {path}", success=False)

            # Check file size (limit to 500KB)
            size = file_path.stat().st_size
            if size > 512_000:
                return ToolResult(
                    error=f"File too large ({size // 1024}KB). Use line ranges to read specific sections.",
                    success=False,
                )

            content = file_path.read_text(errors="replace")
            lines = content.splitlines(keepends=True)
            total_lines = len(lines)

            if start_line or end_line:
                start = max(1, start_line) - 1  # Convert to 0-indexed
                end = min(total_lines, end_line) if end_line else total_lines
                selected = lines[start:end]
                header = f"File: {path} (lines {start + 1}-{end} of {total_lines})\n"
                content = header + "".join(selected)
            else:
                # Truncate if too many lines
                if total_lines > 500:
                    content = "".join(lines[:500])
                    content += f"\n... ({total_lines - 500} more lines, use start_line/end_line to read more)"

            return ToolResult(content=content)
        except Exception as e:
            return ToolResult(error=str(e), success=False)


class WriteFileTool(Tool):
    """Create a new file or overwrite an existing one."""

    name = "write_file"
    description = "Create a new file or overwrite an existing file with the given content."
    requires_confirmation = True
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the file to create/overwrite.",
            },
            "content": {
                "type": "string",
                "description": "The content to write to the file.",
            },
        },
        "required": ["path", "content"],
    }

    async def execute(self, path: str, content: str, **kw) -> ToolResult:
        try:
            file_path = Path(path).expanduser().resolve()
            file_path.parent.mkdir(parents=True, exist_ok=True)

            existed = file_path.exists()
            file_path.write_text(content)

            action = "Overwritten" if existed else "Created"
            lines = content.count("\n") + 1
            return ToolResult(
                content=f"{action}: {path} ({lines} lines)",
                metadata={"action": action.lower(), "path": str(file_path), "lines": lines},
            )
        except Exception as e:
            return ToolResult(error=str(e), success=False)


class EditFileTool(Tool):
    """Edit a file by replacing specific text."""

    name = "edit_file"
    description = (
        "Edit a file by replacing an exact text match with new content. "
        "The old_text must match exactly (including whitespace). "
        "Use this for surgical edits instead of rewriting entire files."
    )
    requires_confirmation = True
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the file to edit.",
            },
            "old_text": {
                "type": "string",
                "description": "The exact text to find and replace. Must match exactly.",
            },
            "new_text": {
                "type": "string",
                "description": "The replacement text.",
            },
        },
        "required": ["path", "old_text", "new_text"],
    }

    async def execute(self, path: str, old_text: str, new_text: str, **kw) -> ToolResult:
        try:
            file_path = Path(path).expanduser().resolve()
            if not file_path.exists():
                return ToolResult(error=f"File not found: {path}", success=False)

            content = file_path.read_text()

            # Check that old_text exists exactly once
            count = content.count(old_text)
            if count == 0:
                return ToolResult(
                    error=f"Text not found in {path}. Make sure old_text matches exactly.",
                    success=False,
                )
            if count > 1:
                return ToolResult(
                    error=f"Found {count} matches in {path}. old_text must be unique. Add more context.",
                    success=False,
                )

            # Perform replacement
            new_content = content.replace(old_text, new_text, 1)
            file_path.write_text(new_content)

            # Summary
            old_lines = old_text.count("\n") + 1
            new_lines = new_text.count("\n") + 1
            return ToolResult(
                content=f"Edited: {path} (replaced {old_lines} lines with {new_lines} lines)",
                metadata={"path": str(file_path), "old_lines": old_lines, "new_lines": new_lines},
            )
        except Exception as e:
            return ToolResult(error=str(e), success=False)


class ListDirTool(Tool):
    """List the contents of a directory."""

    name = "list_dir"
    description = "List files and directories in the given path. Shows file sizes and directory child counts."
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the directory to list. Defaults to current directory.",
            },
            "recursive": {
                "type": "boolean",
                "description": "If true, list recursively (max 3 levels deep). Default false.",
            },
            "max_depth": {
                "type": "integer",
                "description": "Maximum depth for recursive listing. Default 3.",
            },
        },
        "required": [],
    }

    async def execute(
        self, path: str = ".", recursive: bool = False, max_depth: int = 3, **kw
    ) -> ToolResult:
        try:
            dir_path = Path(path).expanduser().resolve()
            if not dir_path.exists():
                return ToolResult(error=f"Directory not found: {path}", success=False)
            if not dir_path.is_dir():
                return ToolResult(error=f"Not a directory: {path}", success=False)

            lines = [f"Directory: {dir_path}\n"]
            self._list_entries(dir_path, lines, depth=0, max_depth=max_depth if recursive else 0)

            return ToolResult(content="\n".join(lines))
        except Exception as e:
            return ToolResult(error=str(e), success=False)

    def _list_entries(
        self, dir_path: Path, lines: list[str], depth: int, max_depth: int
    ) -> None:
        """Recursively list directory entries."""
        try:
            entries = sorted(dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            lines.append(f"{'  ' * depth}  [permission denied]")
            return

        for entry in entries:
            # Skip hidden files and common noise
            if entry.name.startswith(".") and entry.name not in (".env",):
                continue
            if entry.name in ("__pycache__", "node_modules", ".git", "venv", ".venv"):
                continue

            indent = "  " * depth
            if entry.is_dir():
                try:
                    child_count = sum(1 for _ in entry.iterdir())
                except PermissionError:
                    child_count = 0
                lines.append(f"{indent}  📁 {entry.name}/ ({child_count} items)")
                if depth < max_depth:
                    self._list_entries(entry, lines, depth + 1, max_depth)
            else:
                size = entry.stat().st_size
                size_str = self._format_size(size)
                lines.append(f"{indent}  📄 {entry.name} ({size_str})")

        if len(lines) > 200:
            lines.append("... (truncated)")

    @staticmethod
    def _format_size(size: int) -> str:
        if size < 1024:
            return f"{size}B"
        elif size < 1024 * 1024:
            return f"{size // 1024}KB"
        else:
            return f"{size // (1024 * 1024)}MB"
