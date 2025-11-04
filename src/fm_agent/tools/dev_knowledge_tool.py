"""Developer knowledge tools wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class DevKnowledgeFetchTool(Tool):
    """Tool for fetching developer knowledge entries."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "dev_knowledge_fetch"

    @override
    def get_description(self) -> str:
        return """Fetch specific developer knowledge entries by ID or query.
* Retrieve stored development insights and solutions
* Search by keywords or categories
* Access accumulated development knowledge
* Useful for finding solutions to common development problems"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="Search query for knowledge entries",
                required=False,
            ),
            ToolParameter(
                name="entry_id",
                type="string",
                description="Specific entry ID to fetch",
                required=False,
            ),
            ToolParameter(
                name="category",
                type="string",
                description="Filter by knowledge category",
                required=False,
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
            tool_func = get_tool("dev_knowledge_fetch")
            if not tool_func:
                return ToolExecResult(error="dev_knowledge_fetch tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {}
            if "query" in arguments:
                params["query"] = arguments["query"]
            if "entry_id" in arguments:
                params["entry_id"] = arguments["entry_id"]
            if "category" in arguments:
                params["category"] = arguments["category"]
            if "max_results" in arguments:
                params["max_results"] = arguments["max_results"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Dev knowledge fetch tool error: {exc}", error_code=-1)


class DevKnowledgeListTool(Tool):
    """Tool for listing developer knowledge entries."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "dev_knowledge_list"

    @override
    def get_description(self) -> str:
        return """List available developer knowledge entries with filtering.
* Browse all stored knowledge entries
* Filter by categories or tags
* Get overview of available development knowledge
* Useful for discovering relevant insights and solutions"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="category",
                type="string",
                description="Filter by knowledge category",
                required=False,
            ),
            ToolParameter(
                name="tags",
                type="array",
                description="Filter by tags",
                required=False,
            ),
            ToolParameter(
                name="max_results",
                type="integer",
                description="Maximum number of results to return (default: 50)",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("dev_knowledge_list")
            if not tool_func:
                return ToolExecResult(error="dev_knowledge_list tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {}
            if "category" in arguments:
                params["category"] = arguments["category"]
            if "tags" in arguments:
                params["tags"] = arguments["tags"]
            if "max_results" in arguments:
                params["max_results"] = arguments["max_results"]

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Dev knowledge list tool error: {exc}", error_code=-1)