"""OpenHands-style editor tool wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class OHEditorTool(Tool):
    """Tool for OpenHands-style file editing operations."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "oh_editor"

    @override
    def get_description(self) -> str:
        return """OpenHands-style file editor with view, create, str_replace, and insert operations.
* View file contents with optional line ranges
* Create new files with content
* String replacement with old_string/new_string
* Insert content at specific line numbers
* Built-in linting and history tracking
* Supports large files with size limits"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description="Editor command to execute",
                enum=["view", "create", "str_replace", "insert"],
                required=True,
            ),
            ToolParameter(
                name="path",
                type="string",
                description="File path relative to project root",
                required=True,
            ),
            ToolParameter(
                name="old_string",
                type="string",
                description="String to replace (for str_replace command)",
                required=False,
            ),
            ToolParameter(
                name="new_string",
                type="string",
                description="Replacement string (for str_replace command)",
                required=False,
            ),
            ToolParameter(
                name="insert_line",
                type="integer",
                description="Line number to insert at (for insert command)",
                required=False,
            ),
            ToolParameter(
                name="new_content",
                type="string",
                description="New file content (for create command)",
                required=False,
            ),
            ToolParameter(
                name="view_range",
                type="array",
                description="Line range to view [start, end] (for view command)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("oh_editor")
            if not tool_func:
                return ToolExecResult(error="oh_editor tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters - pass all arguments
            params = arguments.copy()

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"OH editor tool error: {exc}", error_code=-1)