"""Unified shell tool implementation using the shell abstraction layer."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolCallArguments, ToolExecResult, ToolParameter
from .shell_core import UnifiedShellTool


class ShellTool(Tool):
    """Unified shell tool for executing commands with automatic mode selection."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None):
        super().__init__(model_provider)
        self._shell = UnifiedShellTool(root_path or Path.cwd())

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "unified_shell_tool"

    @override
    def get_description(self) -> str:
        return """Unified shell command execution tool with automatic mode selection.

This tool automatically chooses between one-shot execution and persistent sessions
based on command characteristics:

One-shot mode (subprocess):
- Simple, independent commands
- No state persistence needed
- Better timeout control
- Lower resource usage

Session mode (persistent shell):
- Commands that change directory or environment
- Multi-step workflows requiring state
- Complex shell constructs (loops, conditionals)
- Interactive operations

The tool automatically detects when to use each mode, but you can override
with the 'force_session' parameter.
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description="The shell command to execute.",
                required=True,
            ),
            ToolParameter(
                name="timeout",
                type="number",
                description="Timeout in seconds (default: 60, null for no timeout).",
                required=False,
            ),
            ToolParameter(
                name="force_session",
                type="boolean",
                description="Force session mode (true) or one-shot mode (false). If not specified, mode is auto-detected.",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        command = arguments.get("command")
        if not isinstance(command, str) or not command.strip():
            return ToolExecResult(
                error="Parameter 'command' is required and must be a non-empty string",
                error_code=-1,
            )

        timeout = arguments.get("timeout", 60.0)
        if timeout is not None:
            try:
                timeout = float(timeout)
                if timeout <= 0:
                    return ToolExecResult(
                        error="Parameter 'timeout' must be positive",
                        error_code=-1,
                    )
            except (TypeError, ValueError):
                return ToolExecResult(
                    error="Parameter 'timeout' must be a number or null",
                    error_code=-1,
                )

        force_session = arguments.get("force_session")
        if force_session is not None and not isinstance(force_session, bool):
            return ToolExecResult(
                error="Parameter 'force_session' must be a boolean",
                error_code=-1,
            )

        try:
            result = self._shell.execute_command(
                command=command,
                timeout=timeout,
                use_session=force_session,
            )
            return result
        except Exception as exc:
            return ToolExecResult(
                error=f"Shell tool execution failed: {exc}",
                error_code=-1,
            )

    def close(self) -> None:
        """Clean up shell resources."""
        self._shell.close()