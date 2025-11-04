"""Knowledge base tools wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class BuildKnowledgeTool(Tool):
    """Tool for building project knowledge index."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "build_knowledge"

    @override
    def get_description(self) -> str:
        return """Build searchable knowledge index from project files.
* Indexes text content from source files
* Configurable file patterns and chunk sizes
* Supports incremental updates
* Enables semantic search across codebase"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="patterns",
                type=["string", "array"],
                description="File patterns to include (default: common source files)",
                required=False,
            ),
            ToolParameter(
                name="chunk_size",
                type="integer",
                description="Text chunk size for indexing (default: 1000)",
                required=False,
            ),
            ToolParameter(
                name="chunk_overlap",
                type="integer",
                description="Overlap between chunks (default: 200)",
                required=False,
            ),
            ToolParameter(
                name="force_rebuild",
                type="boolean",
                description="Force complete rebuild of index (default: false)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("build_project_knowledge")
            if not tool_func:
                return ToolExecResult(error="build_project_knowledge tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {}
            if "patterns" in arguments:
                params["patterns"] = arguments["patterns"]
            if "chunk_size" in arguments:
                params["chunk_size"] = arguments["chunk_size"]
            if "chunk_overlap" in arguments:
                params["chunk_overlap"] = arguments["chunk_overlap"]
            if "force_rebuild" in arguments:
                params["force_rebuild"] = arguments["force_rebuild"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Build knowledge tool error: {exc}", error_code=-1)


class SearchKnowledgeTool(Tool):
    """Tool for searching project knowledge index."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "search_knowledge"

    @override
    def get_description(self) -> str:
        return """Search the project knowledge index for relevant content.
* Semantic search across indexed codebase
* Returns relevant code snippets and files
* Configurable result limits
* Useful for finding related code and documentation"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="Search query string",
                required=True,
            ),
            ToolParameter(
                name="max_results",
                type="integer",
                description="Maximum number of results to return (default: 10)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("search_project_knowledge")
            if not tool_func:
                return ToolExecResult(error="search_project_knowledge tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {"query": arguments["query"]}
            if "max_results" in arguments:
                params["max_results"] = arguments["max_results"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Search knowledge tool error: {exc}", error_code=-1)