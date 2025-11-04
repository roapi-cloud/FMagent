"""Directory viewing tool wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class ViewDirectoryTool(Tool):
    """Tool for viewing directory contents."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "view_directory"

    @override
    def get_description(self) -> str:
        return """View directory contents recursively with optional depth limit.
* Lists all files and subdirectories under a specified path
* Supports depth limiting to control output size
* Returns relative paths from the project root
* Useful for exploring project structure and finding files"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                type="string",
                description="Directory path to view relative to project root (default: '.')",
                required=False,
            ),
            ToolParameter(
                name="depth",
                type="integer",
                description="Maximum depth to traverse (0 = only directory itself, 1 = direct children, etc.)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("view_directory")
            if not tool_func:
                return ToolExecResult(error="view_directory tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {}
            if "path" in arguments:
                params["path"] = arguments["path"]
            if "depth" in arguments:
                params["depth"] = arguments["depth"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"View directory tool error: {exc}", error_code=-1)