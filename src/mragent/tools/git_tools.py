"""Git integration tools."""

from __future__ import annotations

import os
from typing import Any

from mragent.tools.base import Tool, ToolResult


class GitStatusTool(Tool):
    """Show git repository status."""

    name = "git_status"
    description = "Show the current git repository status including modified, staged, and untracked files."
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path to the git repository. Defaults to current directory.",
            },
        },
        "required": [],
    }

    async def execute(self, path: str = "", **kw) -> ToolResult:
        try:
            import git
            repo = git.Repo(path or os.getcwd(), search_parent_directories=True)

            lines = [f"Branch: {repo.active_branch.name}\n"]

            # Staged files
            staged = repo.index.diff("HEAD")
            if staged:
                lines.append("Staged:")
                for d in staged:
                    lines.append(f"  {d.change_type}: {d.a_path}")
                lines.append("")

            # Modified (unstaged)
            modified = repo.index.diff(None)
            if modified:
                lines.append("Modified (unstaged):")
                for d in modified:
                    lines.append(f"  {d.change_type}: {d.a_path}")
                lines.append("")

            # Untracked
            untracked = repo.untracked_files
            if untracked:
                lines.append("Untracked:")
                for f in untracked[:20]:
                    lines.append(f"  {f}")
                if len(untracked) > 20:
                    lines.append(f"  ... ({len(untracked) - 20} more)")
                lines.append("")

            if len(lines) == 1:
                lines.append("Clean working tree — no changes.")

            return ToolResult(content="\n".join(lines))
        except ImportError:
            return ToolResult(error="GitPython not installed", success=False)
        except Exception as e:
            return ToolResult(error=f"Git error: {str(e)}", success=False)


class GitDiffTool(Tool):
    """Show git diff for files."""

    name = "git_diff"
    description = "Show the git diff of modified files. Can diff specific files or the entire working tree."
    requires_confirmation = False
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Specific file to diff, or empty for all changes.",
            },
            "staged": {
                "type": "boolean",
                "description": "If true, show staged (--cached) diff. Default false.",
            },
        },
        "required": [],
    }

    async def execute(self, path: str = "", staged: bool = False, **kw) -> ToolResult:
        try:
            import git
            repo = git.Repo(os.getcwd(), search_parent_directories=True)

            args = []
            if staged:
                args.append("--cached")
            if path:
                args.append("--")
                args.append(path)

            diff_text = repo.git.diff(*args)

            if not diff_text:
                return ToolResult(content="No differences found.")

            # Truncate very large diffs
            if len(diff_text) > 10_000:
                diff_text = diff_text[:10_000] + "\n... (diff truncated)"

            return ToolResult(content=diff_text)
        except ImportError:
            return ToolResult(error="GitPython not installed", success=False)
        except Exception as e:
            return ToolResult(error=f"Git error: {str(e)}", success=False)
