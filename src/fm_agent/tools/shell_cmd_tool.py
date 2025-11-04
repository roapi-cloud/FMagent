"""Shell command execution tool wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class ShellCmdTool(Tool):
    """Tool for executing shell commands."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "run_shell_cmd"

    @override
    def get_description(self) -> str:
        return """Execute shell commands with timeout and output capture.
* Runs commands in the project root directory
* Configurable timeout to prevent hanging
* Captures both stdout and stderr
* Useful for running build commands, tests, and system operations"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description="Shell command to execute",
                required=True,
            ),
            ToolParameter(
                name="timeout",
                type="number",
                description="Command timeout in seconds (default: 60)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("run_shell_cmd")
            if not tool_func:
                return ToolExecResult(error="run_shell_cmd tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {"command": arguments["command"]}
            if "timeout" in arguments:
                params["timeout"] = arguments["timeout"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Shell command tool error: {exc}", error_code=-1)