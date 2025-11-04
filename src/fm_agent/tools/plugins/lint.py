"""Lint plugin for validating edits."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, TYPE_CHECKING, Any, Dict

from .base import EditPlugin, EditResult

if TYPE_CHECKING:
    from ..standalone.linter import DefaultLinter


class LintPlugin(EditPlugin):
    """Plugin for linting edits."""

    def __init__(self, linter=None):
        if linter is None:
            # Import here to avoid circular imports
            try:
                from ..standalone.linter import DefaultLinter
                linter = DefaultLinter()
            except ImportError:
                linter = None
        self.linter = linter

    def name(self) -> str:
        return "lint"

    def pre_edit(self, path: Path, operation: str, **kwargs) -> None:
        pass

    def post_edit(self, path: Path, operation: str, result: EditResult, **kwargs) -> None:
        if self.linter and operation in ("str_replace", "insert") and result.old_content and result.new_content:
            try:
                lint_results = self._run_lint(result.old_content, result.new_content, path)
                if lint_results:
                    result.lint_results = [r.__dict__ if hasattr(r, '__dict__') else r for r in lint_results]
            except Exception:
                pass  # Ignore lint errors

    def _run_lint(self, old_content: str, new_content: str, path: Path) -> Optional[List]:
        try:
            from tempfile import TemporaryDirectory

            with TemporaryDirectory() as tmpdir:
                old_path = Path(tmpdir) / f"old_{path.name}"
                new_path = Path(tmpdir) / f"new_{path.name}"
                old_path.write_text(old_content, encoding="utf-8")
                new_path.write_text(new_content, encoding="utf-8")
                return self.linter.lint_file_diff(str(old_path.resolve()), str(new_path.resolve()))
        except Exception:
            return None