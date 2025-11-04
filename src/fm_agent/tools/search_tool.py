"""File search tool wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class SearchTool(Tool):
    """Tool for searching files by keywords."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "search_files"

    @override
    def get_description(self) -> str:
        return """Search files recursively for regex keywords using ripgrep.
* Fast text search across entire codebase
* Supports regex patterns for flexible matching
* Configurable result limits to control output size
* Useful for finding specific code patterns, function names, or text content"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="directory",
                type="string",
                description="Directory to search relative to project root (default: '.')",
                required=False,
            ),
            ToolParameter(
                name="keywords",
                type=["string", "array"],
                description="Regex patterns to search for (string or array of strings)",
                required=True,
            ),
            ToolParameter(
                name="max_results",
                type="integer",
                description="Maximum results per keyword (default: 100)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("search_files_by_keywords")
            if not tool_func:
                return ToolExecResult(error="search_files_by_keywords tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {"keywords": arguments["keywords"]}
            if "directory" in arguments:
                params["directory"] = arguments["directory"]
            if "max_results" in arguments:
                params["max_results"] = arguments["max_results"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Search tool error: {exc}", error_code=-1)