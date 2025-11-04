"""File viewing tool wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class FileViewTool(Tool):
    """Tool for viewing file contents."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "view_file"

    @override
    def get_description(self) -> str:
        return """View text content of files with optional line range and size limits.
* Reads text files with line number support
* Supports partial file reading (start/end lines)
* Automatic size limiting to prevent large outputs
* Useful for examining source code, configuration files, and documentation"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                type="string",
                description="File path to view relative to project root",
                required=True,
            ),
            ToolParameter(
                name="start_line",
                type="integer",
                description="1-based start line number (default: 1)",
                required=False,
            ),
            ToolParameter(
                name="end_line",
                type="integer",
                description="Inclusive end line number (default: end of file)",
                required=False,
            ),
            ToolParameter(
                name="max_bytes",
                type="integer",
                description="Maximum bytes to return (default: 65536)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("view_file_content")
            if not tool_func:
                return ToolExecResult(error="view_file_content tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {"path": arguments["path"]}
            if "start_line" in arguments:
                params["start_line"] = arguments["start_line"]
            if "end_line" in arguments:
                params["end_line"] = arguments["end_line"]
            if "max_bytes" in arguments:
                params["max_bytes"] = arguments["max_bytes"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"File view tool error: {exc}", error_code=-1)