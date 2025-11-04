"""Standalone file viewing tools."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable

from .registry import ToolContext, ToolResult, register_tool


@register_tool("view_file_content")
def view_file_content(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    """Return text content of a file relative to the root.

    Parameters:
    - ``path`` (str, required): target file relative to root directory.
    - ``start_line`` (int, optional): 1-based start line (defaults to 1).
    - ``end_line`` (int, optional): inclusive end line; if omitted, reads to EOF.
    - ``max_bytes`` (int, optional): soft limit on returned bytes to prevent
      gigantic outputs (default 64k).
    """

    rel_path = params.get("path")
    if not rel_path or not isinstance(rel_path, str):
        return ToolResult(ok=False, error="'path' must be provided")

    start_line = _coerce_positive_int(params.get("start_line"), name="start_line", default=1)
    if isinstance(start_line, str):
        return ToolResult(ok=False, error=start_line)

    end_line = _coerce_positive_int(params.get("end_line"), name="end_line", default=None)
    if isinstance(end_line, str):
        return ToolResult(ok=False, error=end_line)

    max_bytes_value = _coerce_positive_int(params.get("max_bytes"), name="max_bytes", default=64_000)
    if isinstance(max_bytes_value, str):
        return ToolResult(ok=False, error=max_bytes_value)

    root = context.root_path.resolve()
    file_path = (root / rel_path).resolve()
    try:
        file_path.relative_to(root)
    except ValueError:
        return ToolResult(ok=False, error="Requested path escapes the root directory")

    if not file_path.exists() or not file_path.is_file():
        return ToolResult(ok=False, error=f"File '{rel_path}' does not exist")

    try:
        content = _read_range(file_path, start_line=start_line, end_line=end_line)
    except Exception as exc:  # pragma: no cover - defensive
        return ToolResult(ok=False, error=f"Failed to read file: {exc}")

    if max_bytes_value is not None and len(content.encode("utf-8")) > max_bytes_value:
        truncated = content.encode("utf-8")[:max_bytes_value].decode("utf-8", errors="ignore")
        return ToolResult(
            ok=True,
            output={
                "path": rel_path,
                "start_line": start_line,
                "end_line": end_line,
                "truncated": True,
                "content": truncated,
            },
            error=None,
        )

    return ToolResult(
        ok=True,
        output={
            "path": rel_path,
            "start_line": start_line,
            "end_line": end_line,
            "truncated": False,
            "content": content,
        },
    )


def _read_range(path: Path, start_line: int, end_line: int | None) -> str:
    if start_line < 1:
        raise ValueError("start_line must be >= 1")

    lines: Iterable[str]
    with path.open("r", encoding="utf-8") as handle:
        if start_line == 1 and end_line is None:
            return handle.read()

        collected: list[str] = []
        for idx, line in enumerate(handle, start=1):
            if idx < start_line:
                continue
            if end_line is not None and idx > end_line:
                break
            collected.append(line)
    return "".join(collected)


def _coerce_positive_int(value: object, *, name: str, default: int | None) -> int | None | str:
    if value is None:
        return default
    try:
        converted = int(value)
    except (TypeError, ValueError):
        return f"{name} must be an integer"
    if converted <= 0:
        return f"{name} must be positive"
    return converted
