"""Standalone OpenHands-style editor tool."""
from __future__ import annotations

import mimetypes
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional

from ..edit_core import EditKernel, EditResult, HistoryPlugin, LintPlugin, PathSecurityPlugin
from .constants import (
    DIRECTORY_CONTENT_TRUNCATED_NOTICE,
    FILE_CONTENT_TRUNCATED_NOTICE,
    MAX_RESPONSE_LEN_CHAR,
    SNIPPET_CONTEXT_WINDOW,
)
from .linter import LintResult
from .registry import ToolContext, ToolResult, register_tool
from .utils import maybe_truncate


SUPPORTED_COMMANDS = {"view", "create", "str_replace", "insert"}


@dataclass
class EditorResult:
    message: str
    path: str
    command: str
    new_content: Optional[str] = None
    old_content: Optional[str] = None
    lint_results: Optional[List[LintResult]] = None
    prev_exist: bool = True
    content: Optional[str] = None

    def to_payload(self) -> Dict[str, object]:
        data = asdict(self)
        if self.lint_results is not None:
            data["lint_results"] = [lint.__dict__ for lint in self.lint_results]
        return data


class EditorError(Exception):
    pass


class StandaloneOHEditor:
    MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

    def __init__(self, root_path: Optional[Path] = None) -> None:
        self._kernel = EditKernel(root_path or Path.cwd())
        # Add plugins for history and linting
        self._kernel.add_plugin(HistoryPlugin(max_history=10))
        self._kernel.add_plugin(LintPlugin())
        self._kernel.add_plugin(PathSecurityPlugin(self._kernel.root_path))

    def execute(self, context: ToolContext, params: Dict[str, object]) -> ToolResult:
        command = params.get("command")
        if not isinstance(command, str) or command not in SUPPORTED_COMMANDS:
            return ToolResult(ok=False, error=f"command must be one of {sorted(SUPPORTED_COMMANDS)}")

        raw_path = params.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            return ToolResult(ok=False, error="path must be a non-empty string")

        root = context.root_path.resolve()
        target = self._resolve_path(root, raw_path)
        rel_path = str(target.relative_to(root))

        try:
            # Use EditKernel for all operations
            if command == "view":
                view_range = params.get("view_range")
                kernel_result = self._kernel.execute("view", target, view_range=view_range)
            elif command == "create":
                file_text = params.get("file_text")
                if not isinstance(file_text, str):
                    raise EditorError("file_text is required for create")
                kernel_result = self._kernel.execute("create", target, file_text=file_text)
            elif command == "str_replace":
                old_str = params.get("old_str")
                new_str = params.get("new_str", "")
                if not isinstance(old_str, str) or not old_str:
                    raise EditorError("old_str must be a non-empty string")
                if not isinstance(new_str, str):
                    raise EditorError("new_str must be a string")
                kernel_result = self._kernel.execute("str_replace", target, old_str=old_str, new_str=new_str)
            elif command == "insert":
                insert_line = params.get("insert_line")
                new_str = params.get("new_str")
                if not isinstance(insert_line, int):
                    raise EditorError("insert_line must be an integer")
                if not isinstance(new_str, str) or not new_str:
                    raise EditorError("new_str must be a non-empty string for insert")
                kernel_result = self._kernel.execute("insert", target, insert_line=insert_line, new_str=new_str)
            else:  # pragma: no cover - defensive
                raise EditorError(f"Unsupported command {command}")

            # Convert EditResult to EditorResult for API compatibility
            if kernel_result.success:
                editor_result = self._convert_kernel_result_to_editor_result(kernel_result, command, rel_path)
                return ToolResult(ok=True, output=editor_result.to_payload())
            else:
                return ToolResult(ok=False, error=kernel_result.error or kernel_result.message, output={"path": rel_path, "command": command})

        except EditorError as exc:
            return ToolResult(ok=False, error=str(exc), output={"path": rel_path, "command": command})

    def _convert_kernel_result_to_editor_result(self, kernel_result: EditResult, command: str, rel_path: str) -> EditorResult:
        """Convert EditResult from kernel to EditorResult for API compatibility."""
        # For view operations, format the content appropriately
        if command == "view":
            content = kernel_result.content or ""
            if kernel_result.path.endswith("/"):  # Directory listing
                message = f"Directory listing for {rel_path}"
            else:
                message = f"File contents for {rel_path}"
        elif command == "create":
            message = f"Created {rel_path}"
            content = kernel_result.new_content or ""
        else:  # str_replace or insert
            message = kernel_result.message
            content = kernel_result.content or ""

        return EditorResult(
            message=message,
            path=rel_path,
            command=command,
            new_content=kernel_result.new_content,
            old_content=kernel_result.old_content,
            lint_results=kernel_result.lint_results,
            prev_exist=kernel_result.operation != "create",  # create operations have prev_exist=False
            content=content,
        )

    # Helpers --------------------------------------------------------------

    def _resolve_path(self, root: Path, raw_path: str) -> Path:
        target = (root / raw_path).resolve() if not Path(raw_path).is_absolute() else Path(raw_path).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            raise EditorError("Path escapes the allowed project root")
        return target


_EDITOR = StandaloneOHEditor()


@register_tool("oh_editor")
def oh_editor_tool(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    return _EDITOR.execute(context, params)
