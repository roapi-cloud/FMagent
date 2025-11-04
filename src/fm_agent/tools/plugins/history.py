"""History plugin for managing edit history."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .base import EditPlugin, EditResult

if TYPE_CHECKING:
    from ..standalone.edit_history import FileHistoryManager


class HistoryPlugin(EditPlugin):
    """Plugin for managing edit history."""

    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        # Import here to avoid circular imports
        try:
            from ..standalone.edit_history import FileHistoryManager
            self._history_manager = FileHistoryManager(max_history_per_file=max_history)
        except ImportError:
            self._history_manager = None

    def name(self) -> str:
        return "history"

    def pre_edit(self, path: Path, operation: str, **kwargs) -> None:
        if self._history_manager and operation in ("str_replace", "insert"):
            try:
                content = path.read_text(encoding="utf-8")
                self._history_manager.add_history(path, content)
            except Exception:
                pass  # Ignore history errors

    def post_edit(self, path: Path, operation: str, result: EditResult, **kwargs) -> None:
        pass  # History is saved in pre_edit