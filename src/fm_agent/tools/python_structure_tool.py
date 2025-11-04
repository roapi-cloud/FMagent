"""Python structure analysis tool wrapper for FM Agent."""

from __future__ import annotations

from pathlib import Path
from typing import override

from .base import Tool, ToolExecResult, ToolParameter
from .standalone.registry import ToolContext, get_tool


class PythonStructureTool(Tool):
    """Tool for analyzing Python file structure."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._root_path = root_path or Path.cwd()

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "python_structure"

    @override
    def get_description(self) -> str:
        return """Analyze Python file structure and extract classes, functions, and methods.
* Parses Python AST to extract code structure
* Shows class hierarchies and method definitions
* Identifies function signatures and parameters
* Useful for code navigation and understanding project architecture"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                type="string",
                description="Python file path to analyze relative to project root",
                required=True,
            ),
        ]

    @override
    async def execute(self, arguments: dict) -> ToolExecResult:
        try:
            # Get the standalone tool function
            tool_func = get_tool("view_python_structure")
            if not tool_func:
                return ToolExecResult(error="view_python_structure tool not found", error_code=-1)

            # Create tool context
            context = ToolContext(root_path=self._root_path)

            # Prepare parameters
            params = {"path": arguments["path"]}

            # Execute the tool
            result = tool_func(context, params)

            if result.ok:
                return ToolExecResult(output=result.output)
            else:
                return ToolExecResult(error=result.error or "Unknown error", error_code=-1)

        except Exception as exc:
            return ToolExecResult(error=f"Python structure tool error: {exc}", error_code=-1)