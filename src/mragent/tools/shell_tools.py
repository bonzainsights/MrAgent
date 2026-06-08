"""Shell execution tools."""

from __future__ import annotations

import asyncio
import os
from typing import Any

from mragent.tools.base import Tool, ToolResult


class RunCommandTool(Tool):
    """Execute a shell command."""

    name = "run_command"
    description = (
        "Execute a shell command in the user's terminal. "
        "Use this to run tests, build projects, check file status, etc. "
        "Commands are run in the current working directory."
    )
    requires_confirmation = True
    parameters = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The shell command to execute.",
            },
            "cwd": {
                "type": "string",
                "description": "Working directory for the command. Defaults to current directory.",
            },
            "timeout": {
                "type": "integer",
                "description": "Timeout in seconds. Default 60.",
            },
        },
        "required": ["command"],
    }

    # Commands that are blocked for safety
    DENY_LIST = [
        "rm -rf /",
        "rm -rf /*",
        "mkfs",
        "dd if=",
        "> /dev/sda",
        "chmod -R 777 /",
        ":(){ :|:& };:",
    ]

    async def execute(
        self, command: str, cwd: str = "", timeout: int = 60, **kw
    ) -> ToolResult:
        # Safety check
        for denied in self.DENY_LIST:
            if denied in command:
                return ToolResult(
                    error=f"Command blocked for safety: contains '{denied}'",
                    success=False,
                )

        work_dir = cwd or os.getcwd()

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=work_dir,
                env={**os.environ, "PAGER": "cat"},
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=timeout
                )
            except asyncio.TimeoutError:
                proc.kill()
                return ToolResult(
                    error=f"Command timed out after {timeout}s: {command}",
                    success=False,
                )

            stdout_text = stdout.decode("utf-8", errors="replace").strip()
            stderr_text = stderr.decode("utf-8", errors="replace").strip()

            # Truncate very long output
            max_len = 10_000
            if len(stdout_text) > max_len:
                stdout_text = stdout_text[:max_len] + f"\n... (truncated, {len(stdout_text)} total chars)"
            if len(stderr_text) > max_len:
                stderr_text = stderr_text[:max_len] + f"\n... (truncated)"

            output_parts = []
            if stdout_text:
                output_parts.append(stdout_text)
            if stderr_text:
                output_parts.append(f"STDERR:\n{stderr_text}")

            output = "\n".join(output_parts) if output_parts else "(no output)"
            success = proc.returncode == 0

            return ToolResult(
                content=f"Exit code: {proc.returncode}\n{output}",
                success=success,
                metadata={
                    "exit_code": proc.returncode,
                    "command": command,
                    "cwd": work_dir,
                },
            )
        except Exception as e:
            return ToolResult(error=f"Failed to execute command: {str(e)}", success=False)
