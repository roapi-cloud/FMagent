"""JSON editing tool for structured JSON file modifications."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, override

from .base import (
    Tool,
    ToolCallArguments,
    ToolError,
    ToolExecResult,
    ToolParameter,
    clip_output,
)
from .edit_core import EditKernel


class JSONEditTool(Tool):
    """Tool for editing JSON files using JSONPath expressions."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None) -> None:
        super().__init__(model_provider)
        self._kernel = EditKernel(root_path or Path.cwd())

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "json_edit_tool"

    @override
    def get_description(self) -> str:
        return """Tool for editing JSON files with JSONPath expressions
* Supports targeted modifications to JSON structures using JSONPath syntax
* Operations: view, set, add, remove, append, upsert
* JSONPath examples: '$.users[0].name', '$.config.database.host', '$.items[*].price'
* Safe JSON parsing and validation with detailed error messages
* Preserves JSON formatting where possible

Operation details:
- `view`: Display JSON content or specific paths
- `set`: Update existing values at specified paths
- `add`: Add new key-value pairs (for objects) or insert into arrays
- `remove`: Delete elements at specified paths
- `append`: Append values to existing arrays
- `upsert`: Update if path exists, create if path doesn't exist

JSONPath syntax supported:
- `$` - root element
- `.key` - object property access
- `[index]` - array index access
- `[*]` - all elements in array/object
- `..key` - recursive descent (find key at any level)
- `[start:end]` - array slicing
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="operation",
                type="string",
                description="The operation to perform on the JSON file.",
                required=True,
                enum=["view", "set", "add", "remove", "append", "upsert"],
            ),
            ToolParameter(
                name="file_path",
                type="string",
                description=(
                    "The full, ABSOLUTE path to the JSON file to edit. You MUST combine the "
                    "[Project root path] with the file's relative path to construct this. Relative paths are NOT allowed."
                ),
                required=True,
            ),
            ToolParameter(
                name="json_path",
                type="string",
                description=(
                    "JSONPath expression to specify the target location (e.g., '$.users[0].name', "
                    "'$.config.database'). Required for set, add, and remove operations. Optional for view to show specific paths."
                ),
                required=False,
            ),
            ToolParameter(
                name="value",
                type=["string", "number", "boolean", "object", "array", "null"],
                description="The value to set or add. Required for set and add operations.",
                required=False,
            ),
            ToolParameter(
                name="pretty_print",
                type="boolean",
                description="Whether to format JSON output with indentation. Defaults to true.",
                required=False,
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        try:
            operation = str(arguments.get("operation", "")).strip().lower()
            if not operation:
                return ToolExecResult(error="operation parameter is required", error_code=-1)

            file_path_arg = arguments.get("file_path")
            if not isinstance(file_path_arg, str) or not file_path_arg:
                return ToolExecResult(error="file_path parameter is required", error_code=-1)
            file_path = Path(file_path_arg)

            json_path_arg = arguments.get("json_path")
            if json_path_arg is not None and not isinstance(json_path_arg, str):
                return ToolExecResult(error="json_path must be a string", error_code=-1)

            pretty_print = arguments.get("pretty_print", True)
            if not isinstance(pretty_print, bool):
                return ToolExecResult(error="pretty_print must be a boolean", error_code=-1)

            # Map operations to kernel operations
            if operation == "view":
                kernel_op = "json_view"
                kwargs = {"json_path": json_path_arg}
            elif operation == "set":
                if json_path_arg is None:
                    return ToolExecResult(
                        error="json_path parameter is required for 'set'", error_code=-1
                    )
                value = arguments.get("value")
                if value is None:
                    return ToolExecResult(
                        error="value parameter is required for 'set'", error_code=-1
                    )
                kernel_op = "json_set"
                kwargs = {"json_path": json_path_arg, "value": value}
            elif operation == "add":
                if json_path_arg is None:
                    return ToolExecResult(
                        error="json_path parameter is required for 'add'", error_code=-1
                    )
                value = arguments.get("value")
                if value is None:
                    return ToolExecResult(
                        error="value parameter is required for 'add'", error_code=-1
                    )
                kernel_op = "json_add"
                kwargs = {"json_path": json_path_arg, "value": value}
            elif operation == "remove":
                if json_path_arg is None:
                    return ToolExecResult(
                        error="json_path parameter is required for 'remove'", error_code=-1
                    )
                kernel_op = "json_remove"
                kwargs = {"json_path": json_path_arg}
            elif operation == "append":
                if json_path_arg is None:
                    return ToolExecResult(
                        error="json_path parameter is required for 'append'", error_code=-1
                    )
                value = arguments.get("value")
                if value is None:
                    return ToolExecResult(
                        error="value parameter is required for 'append'", error_code=-1
                    )
                kernel_op = "json_append"
                kwargs = {"json_path": json_path_arg, "value": value}
            elif operation == "upsert":
                if json_path_arg is None:
                    return ToolExecResult(
                        error="json_path parameter is required for 'upsert'", error_code=-1
                    )
                value = arguments.get("value")
                if value is None:
                    return ToolExecResult(
                        error="value parameter is required for 'upsert'", error_code=-1
                    )
                kernel_op = "json_upsert"
                kwargs = {"json_path": json_path_arg, "value": value}
            else:
                return ToolExecResult(
                    error="Unsupported operation. Use one of: view, set, add, remove, append, upsert.",
                    error_code=-1,
                )

            # Execute using kernel
            result = self._kernel.execute(kernel_op, file_path, **kwargs)

            # Convert EditResult to ToolExecResult
            if result.success:
                return self._result_with_output(result.message)
            else:
                return ToolExecResult(error=result.error or result.message, error_code=-1)

        except ToolError as exc:
            return ToolExecResult(error=str(exc), error_code=-1)
        except Exception as exc:  # defensive catch-all
            return ToolExecResult(error=f"JSON edit tool error: {exc}", error_code=-1)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _result_with_output(self, message: str) -> ToolExecResult:
        clipped, clipped_flag = clip_output(message)
        return ToolExecResult(output=clipped, clipped=clipped_flag)
