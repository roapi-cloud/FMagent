"""Path security plugin for validating file access."""

from __future__ import annotations

from pathlib import Path

from .base import EditPlugin, EditResult


class PathSecurityPlugin(EditPlugin):
    """Plugin for path security validation."""

    def __init__(self, root_path: Path):
        self.root_path = root_path.resolve()

    def name(self) -> str:
        return "path_security"

    def pre_edit(self, path: Path, operation: str, **kwargs) -> None:
        resolved = path.resolve()
        try:
            resolved.relative_to(self.root_path)
        except ValueError:
            raise ValueError(f"Path {path} escapes the allowed project root")

    def post_edit(self, path: Path, operation: str, result: EditResult, **kwargs) -> None:
        pass