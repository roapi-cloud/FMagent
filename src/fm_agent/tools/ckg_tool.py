# Copyright (c) 2025 ByteDance Ltd. and/or its affiliates
# SPDX-License-Identifier: MIT

from pathlib import Path
from typing import override

import json
from .base import Tool, ToolCallArguments, ToolExecResult, ToolParameter
from .ckg.ckg_database import CKGDatabase
from .run import MAX_RESPONSE_LEN

CKGToolCommands = ["search_function", "search_class", "search_class_method"]


class CKGTool(Tool):
    """Tool to construct and query the code knowledge graph of a codebase."""

    def __init__(self, model_provider: str | None = None) -> None:
        super().__init__(model_provider)

        # We store the codebase path with built CKG in the following format:
        # {
        #     "codebase_path": {
        #         "db_connection": sqlite3.Connection,
        #         "codebase_snapshot_hash": str,
        #     }
        # }
        self._ckg_databases: dict[Path, CKGDatabase] = {}

    @override
    def get_model_provider(self) -> str | None:
        return self._model_provider

    @override
    def get_name(self) -> str:
        return "ckg"

    @override
    def get_description(self) -> str:
        return """Query the code knowledge graph of a codebase.
* State is persistent across command calls and discussions with the user
* The `search_function` command searches for functions in the codebase
* The `search_class` command searches for classes in the codebase
* The `search_class_method` command searches for class methods in the codebase
* If a `command` generates a long output, it will be truncated and marked with `<response clipped>`
* If multiple entries are found, the tool will return all of them until the truncation is reached.
* By default, the tool will print function or class bodies as well as the file path and line number of the function or class. You can disable this by setting the `print_body` parameter to `false`.
* The CKG is not completely accurate, and may not be able to find all functions or classes in the codebase.
"""

    @override
    def get_parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                type="string",
                description=f"The command to run. Allowed options are {', '.join(CKGToolCommands)}.",
                required=True,
                enum=CKGToolCommands,
            ),
            ToolParameter(
                name="path",
                type="string",
                description="The path to the codebase.",
                required=True,
            ),
            ToolParameter(
                name="identifier",
                type="string",
                description="The identifier of the function or class to search for in the code knowledge graph.",
                required=True,
            ),
            ToolParameter(
                name="print_body",
                type="boolean",
                description="Whether to print the body of the function or class. This is enabled by default.",
                required=False,
            ),
            ToolParameter(
                name="output_format",
                type="string",
                description="Format of output: 'text' (default) or 'json' for structured array of entries.",
                required=False,
                enum=["text", "json"],
            ),
        ]

    @override
    async def execute(self, arguments: ToolCallArguments) -> ToolExecResult:
        command = str(arguments.get("command")) if "command" in arguments else None
        if command is None:
            return ToolExecResult(
                error=f"No command provided for the {self.get_name()} tool",
                error_code=-1,
            )
        path = str(arguments.get("path")) if "path" in arguments else None
        if path is None:
            return ToolExecResult(
                error=f"No path provided for the {self.get_name()} tool",
                error_code=-1,
            )
        identifier = str(arguments.get("identifier")) if "identifier" in arguments else None
        if identifier is None:
            return ToolExecResult(
                error=f"No identifier provided for the {self.get_name()} tool",
                error_code=-1,
            )
        print_body = bool(arguments.get("print_body")) if "print_body" in arguments else True
        output_format = str(arguments.get("output_format", "text")).lower()
        if output_format not in {"text", "json"}:
            return ToolExecResult(error="Invalid output_format. Use 'text' or 'json'", error_code=-1)

        codebase_path = Path(path)
        if not codebase_path.exists():
            return ToolExecResult(
                error=f"Codebase path {path} does not exist",
                error_code=-1,
            )
        if not codebase_path.is_dir():
            return ToolExecResult(
                error=f"Codebase path {path} is not a directory",
                error_code=-1,
            )

        ckg_database = self._ckg_databases.get(codebase_path)
        if ckg_database is None:
            ckg_database = CKGDatabase(codebase_path)
            self._ckg_databases[codebase_path] = ckg_database

        match command:
            case "search_function":
                return self._dispatch_entries(
                    ckg_database.query_function(identifier, entry_type="function"),
                    identifier,
                    print_body,
                    output_format,
                    kind="function",
                )
            case "search_class":
                return self._dispatch_entries(
                    ckg_database.query_class(identifier),
                    identifier,
                    print_body,
                    output_format,
                    kind="class",
                )
            case "search_class_method":
                return self._dispatch_entries(
                    ckg_database.query_function(identifier, entry_type="class_method"),
                    identifier,
                    print_body,
                    output_format,
                    kind="class_method",
                )
            case _:
                return ToolExecResult(error=f"Invalid command: {command}", error_code=-1)

    def _dispatch_entries(self, entries, identifier: str, print_body: bool, output_format: str, kind: str) -> ToolExecResult:
        if output_format == "json":
            data = []
            for e in entries:
                item = {
                    "kind": kind,
                    "identifier": identifier,
                    "file_path": e.file_path,
                    "start_line": e.start_line,
                    "end_line": e.end_line,
                }
                if kind == "class":
                    if getattr(e, "fields", None):
                        item["fields"] = e.fields
                    if getattr(e, "methods", None):
                        item["methods"] = e.methods
                if kind == "class_method":
                    if getattr(e, "parent_class", None):
                        item["parent_class"] = e.parent_class
                if print_body and getattr(e, "body", None):
                    item["body"] = e.body
                data.append(item)
            return ToolExecResult(output=json.dumps(data, ensure_ascii=False))
        # Fallback to text mode using legacy formatting
        if len(entries) == 0:
            return ToolExecResult(output=f"No {kind}s named {identifier} found.")
        output = f"Found {len(entries)} {kind}s named {identifier}:\n"
        index = 1
        for e in entries:
            if kind == "class_method":
                output += f"{index}. {e.file_path}:{e.start_line}-{e.end_line} within class {getattr(e, 'parent_class', '?')}\n"
            else:
                output += f"{index}. {e.file_path}:{e.start_line}-{e.end_line}\n"
            if kind == "class" and getattr(e, "fields", None):
                output += f"Fields:\n{e.fields}\n"
            if kind == "class" and getattr(e, "methods", None):
                output += f"Methods:\n{e.methods}\n"
            if print_body and getattr(e, "body", None):
                output += f"{e.body}\n\n"
            index += 1
            if len(output) > MAX_RESPONSE_LEN:
                output = (
                    output[:MAX_RESPONSE_LEN]
                    + f"\n<response clipped> {len(entries) - index + 1} more entries not shown"
                )
                break
        return ToolExecResult(output=output)

    # Convenience sync wrapper for tests/legacy usage
    def run(self, arguments: dict) -> ToolExecResult:  # type: ignore[override]
        import asyncio
        return asyncio.run(self.execute(arguments))
