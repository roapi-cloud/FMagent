"""Filesystem inspection tool for standalone usage."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from .registry import ToolContext, ToolResult, register_tool


@register_tool("view_directory")
def view_directory(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    """List files under *path* relative to the provided root.

    Parameters are supplied via *params*:
    - ``path`` (str): directory to inspect relative to root (default: '.')
    - ``depth`` (int | None): optional depth limit; 0 means only the directory
      itself, 1 includes direct children, etc.
    """

    rel_path = str(params.get("path", "."))
    depth_param = params.get("depth")
    depth = None
    if depth_param is not None:
        try:
            depth = int(depth_param)
            if depth < 0:
                return ToolResult(ok=False, error="depth must be >= 0")
        except (TypeError, ValueError):
            return ToolResult(ok=False, error="depth must be an integer")

    root = context.root_path
    target = (root / rel_path).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        return ToolResult(ok=False, error="Requested path escapes the root directory")

    if not target.exists():
        return ToolResult(ok=False, error=f"Path '{rel_path}' does not exist")
    if not target.is_dir():
        return ToolResult(ok=False, error=f"Path '{rel_path}' is not a directory")

    entries: List[str] = []
    base_depth = len(target.parts)

    for item in target.rglob("*") if depth is None else _depth_limited_walk(target, depth):
        relative = item.relative_to(root)
        if item.is_dir():
            entries.append(f"{relative}/")
        else:
            entries.append(str(relative))

    entries.sort()
    if target == root:
        base_entry = "."
    else:
        base_entry = str(target.relative_to(root)) + "/"
    entries.insert(0, base_entry)
    return ToolResult(ok=True, output=entries)


def _depth_limited_walk(directory: Path, depth: int) -> List[Path]:
    """Yield files/dirs up to *depth* levels below *directory*."""

    results: List[Path] = []
    for child in directory.iterdir():
        results.append(child)
        if child.is_dir() and depth > 0:
            results.extend(_depth_limited_walk(child, depth - 1))
    return results
