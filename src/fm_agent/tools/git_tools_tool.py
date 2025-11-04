"""Git tools wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class GitToolsTool(Tool):
    """Tool for Git operations."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "git_diff"

    @override
    def get_description(self) -> str:
        return """Get Git repository diff with optional staging and path filters.
* Shows unstaged changes by default
* Can show only staged changes
* Supports path-specific diffs
* Configurable output size limits
* Useful for code review and change tracking"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="staged",
                type="boolean",
                description="Show only staged changes (default: false)",
                required=False,
            ),
            ToolParameter(
                name="paths",
                type="array",
                description="Specific file paths to include in diff",
                required=False,
            ),
            ToolParameter(
                name="max_chars",
                type="integer",
                description="Maximum characters in output (default: 100000)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("git_diff")
            if not tool_func:
                return ToolExecResult(error="git_diff tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {}
            if "staged" in arguments:
                params["staged"] = arguments["staged"]
            if "paths" in arguments:
                params["paths"] = arguments["paths"]
            if "max_chars" in arguments:
                params["max_chars"] = arguments["max_chars"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Git tools error: {exc}", error_code=-1)