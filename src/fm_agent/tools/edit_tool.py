# Copyright (c) 2023 Anthropic
# Copyright (c) 2025 ByteDance Ltd. and/or its affiliates.
# SPDX-License-Identifier: MIT
#
# This file has been modified by ByteDance Ltd. and/or its affiliates. on 13 June 2025
#
# Original file was released under MIT License, with the full license text
# available at https://github.com/anthropics/anthropic-quickstarts/blob/main/LICENSE
#
# This modified file is released under the same license.

from pathlib import Path
from typing import override

from .base import Tool, ToolCallArguments, ToolError, ToolExecResult, ToolParameter
from .edit_core import EditKernel, EditResult
from .run import maybe_truncate, run

EditToolSubCommands = [
    "view",
    "create",
    "str_replace",
    "insert",
]
SNIPPET_LINES: int = 4


class TextEditorTool(Tool):
    """Tool to replace a string in a file."""

    def __init__(self, model_provider: str | None = None, root_path: Path | None = None):
        super().__init__(model_provider)
        self._kernel = EditKernel(root_path or Path.cwd())

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "str_replace_based_edit_tool"

    @override
    def get_description(self) -> str:
        return """Custom editing tool for viewing, creating and editing files
* State is persistent across command calls and discussions with the user
* If `path` is a file, `view` displays the result of applying `cat -n`. If `path` is a directory, `view` lists non-hidden files and directories up to 2 levels deep
* The `create` command cannot be used if the specified `path` already exists as a file !!! If you know that the `path` already exists, please remove it first and then perform the `create` operation!
* If a `command` generates a long output, it will be truncated and marked with `<response clipped>`

Notes for using the `str_replace` command:
* The `old_str` parameter should match EXACTLY one or more consecutive lines from the original file. Be mindful of whitespaces!
* If the `old_str` parameter is not unique in the file, the replacement will not be performed. Make sure to include enough context in `old_str` to make it unique
* The `new_str` parameter should contain the edited lines that should replace the `old_str`
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        """Get the parameters for the str_replace_based_edit_tool."""
        return [
            ToolParameter(
                name="command",
                type="string",
                description=f"The commands to run. Allowed options are: {', '.join(EditToolSubCommands)}.",
                required=True,
                enum=EditToolSubCommands,
            ),
            ToolParameter(
                name="file_text",
                type="string",
                description="Required parameter of `create` command, with the content of the file to be created.",
            ),
            ToolParameter(
                name="insert_line",
                type="integer",
                description="Required parameter of `insert` command. The `new_str` will be inserted AFTER the line `insert_line` of `path`.",
            ),
            ToolParameter(
                name="new_str",
                type="string",
                description="Optional parameter of `str_replace` command containing the new string (if not given, no string will be added). Required parameter of `insert` command containing the string to insert.",
            ),
            ToolParameter(
                name="old_str",
                type="string",
                description="Required parameter of `str_replace` command containing the string in `path` to replace.",
            ),
            ToolParameter(
                name="path",
                type="string",
                description="Absolute path to file or directory, e.g. `/repo/file.py` or `/repo`.",
                required=True,
            ),
            ToolParameter(
                name="view_range",
                type="array",
                description="Optional parameter of `view` command when `path` points to a file. If none is given, the full file is shown. If provided, the file will be shown in the indicated line number range, e.g. [11, 12] will show lines 11 and 12. Indexing at 1 to start. Setting `[start_line, -1]` shows all lines from `start_line` to the end of the file.",
                items={"type": "integer"},
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        """Execute the str_replace_editor tool."""
        command = str(arguments["command"]) if "command" in arguments else None
        if command is None:
            return ToolExecResult(
                error=f"No command provided for the {self.get_name()} tool",
                error_code=-1,
            )
        path = str(arguments["path"]) if "path" in arguments else None
        if path is None:
            return ToolExecResult(
                error=f"No path provided for the {self.get_name()} tool", error_code=-1
            )
        _path = Path(path)
        try:
            self.validate_path(command, _path)

            # Map command to kernel operation
            if command == "view":
                view_range = arguments.get("view_range", None)
                if view_range is None:
                    result = self._kernel.execute("view", _path)
                else:
                    if not (isinstance(view_range, list) and all(isinstance(i, int) for i in view_range)):
                        return ToolExecResult(
                            error="Parameter `view_range` should be a list of integers.",
                            error_code=-1,
                        )
                    result = self._kernel.execute("view", _path, view_range=view_range)
            elif command == "create":
                file_text = arguments.get("file_text", None)
                if not isinstance(file_text, str):
                    return ToolExecResult(
                        error="Parameter `file_text` is required and must be a string for command: create",
                        error_code=-1,
                    )
                result = self._kernel.execute("create", _path, file_text=file_text)
            elif command == "str_replace":
                old_str = arguments.get("old_str") if "old_str" in arguments else None
                if not isinstance(old_str, str):
                    return ToolExecResult(
                        error="Parameter `old_str` is required and should be a string for command: str_replace",
                        error_code=-1,
                    )
                new_str = arguments.get("new_str") if "new_str" in arguments else None
                if not (new_str is None or isinstance(new_str, str)):
                    return ToolExecResult(
                        error="Parameter `new_str` should be a string or null for command: str_replace",
                        error_code=-1,
                    )
                result = self._kernel.execute("str_replace", _path, old_str=old_str, new_str=new_str or "")
            elif command == "insert":
                insert_line = arguments.get("insert_line") if "insert_line" in arguments else None
                if not isinstance(insert_line, int):
                    return ToolExecResult(
                        error="Parameter `insert_line` is required and should be integer for command: insert",
                        error_code=-1,
                    )
                new_str_to_insert = arguments.get("new_str") if "new_str" in arguments else None
                if not isinstance(new_str_to_insert, str):
                    return ToolExecResult(
                        error="Parameter `new_str` is required for command: insert",
                        error_code=-1,
                    )
                result = self._kernel.execute("insert", _path, insert_line=insert_line, new_str=new_str_to_insert)
            else:
                return ToolExecResult(
                    error=f"Unrecognized command {command}. The allowed commands for the {self.name} tool are: {', '.join(EditToolSubCommands)}",
                    error_code=-1,
                )

            # Convert EditResult to ToolExecResult
            if result.success:
                output = result.message
                if result.content:
                    output += "\n" + self._format_content(result.content, str(_path), 1)
                return ToolExecResult(output=output)
            else:
                return ToolExecResult(error=result.error or result.message, error_code=-1)

        except Exception as e:
            return ToolExecResult(error=str(e), error_code=-1)

    def validate_path(self, command: str, path: Path):
        """Validate the path for the str_replace_editor tool."""
        if not path.is_absolute():
            suggested_path = Path("/") / path
            raise ToolError(
                f"The path {path} is not an absolute path, it should start with `/`. Maybe you meant {suggested_path}?"
            )
        # Check if path exists
        if not path.exists() and command != "create":
            raise ToolError(f"The path {path} does not exist. Please provide a valid path.")
        if path.exists() and command == "create":
            raise ToolError(
                f"File already exists at: {path}. Cannot overwrite files using command `create`."
            )
        # Check if the path points to a directory
        if path.is_dir() and command != "view":
            raise ToolError(
                f"The path {path} is a directory and only the `view` command can be used on directories"
            )

    def _format_content(self, content: str, file_descriptor: str, init_line: int = 1) -> str:
        """Format content with line numbers."""
        file_content = maybe_truncate(content)
        file_content = file_content.expandtabs()
        file_content = "\n".join(
            [f"{i + init_line:6}\t{line}" for i, line in enumerate(file_content.split("\n"))]
        )
        return (
            f"Here's the result of running `cat -n` on {file_descriptor}:\n" + file_content + "\n"
        )
