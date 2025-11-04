"""Composite linter mirroring the default tool-set behaviour."""
from __future__ import annotations

import os
from collections import defaultdict
from difflib import SequenceMatcher
from typing import Dict, List

from .base import BaseLinter, LintResult
from .impl.python import PythonLinter
from .impl.treesitter import TreesitterBasicLinter


class DefaultLinter(BaseLinter):
    def __init__(self) -> None:
        self.linters: Dict[str, List[BaseLinter]] = defaultdict(list)
        self.linters[".py"] = [PythonLinter()]

        self.basic_linter = TreesitterBasicLinter()
        for extension in self.basic_linter.supported_extensions:
            self.linters[extension].append(self.basic_linter)
        self._supported_extensions = list(self.linters.keys())

    @property
    def supported_extensions(self) -> List[str]:
        return self._supported_extensions

    def lint(self, file_path: str) -> List[LintResult]:
        if not os.path.isabs(file_path):
            raise ValueError(f"File path {file_path} must be absolute for linting")
        file_extension = os.path.splitext(file_path)[1]
        linters = self.linters.get(file_extension, [])
        for linter in linters:
            results = linter.lint(file_path)
            if results:
                return results
        return []

    def lint_file_diff(self, original_file_path: str, updated_file_path: str) -> List[LintResult]:
        original_lint_errors = self.lint(original_file_path)
        updated_lint_errors = self.lint(updated_file_path)

        with open(original_file_path, "r", encoding="utf-8") as handle:
            old_lines = handle.readlines()
        with open(updated_file_path, "r", encoding="utf-8") as handle:
            new_lines = handle.readlines()

        mapping: Dict[int, int] = {}
        changed_lines: List[int] = []
        for tag, old_start, old_end, new_start, new_end in SequenceMatcher(a=old_lines, b=new_lines).get_opcodes():
            if tag == "equal":
                for idx in range(old_end - old_start):
                    mapping[old_start + idx + 1] = new_start + idx + 1
            elif tag in {"replace", "insert"}:
                for idx in range(new_end - new_start):
                    changed_lines.append(new_start + idx + 1)

        inherited_errors: Dict[int, List[LintResult]] = defaultdict(list)
        for error in original_lint_errors:
            if error.line in mapping:
                inherited_errors[mapping[error.line]].append(error)

        selected: List[LintResult] = []
        for error in updated_lint_errors:
            if error.line in changed_lines:
                selected.append(error)
            elif error.line in inherited_errors:
                prior = inherited_errors[error.line]
                if not any(p.message == error.message and p.column == error.column for p in prior):
                    selected.append(error)
            else:
                selected.append(error)

        selected.sort(key=lambda item: (item.line, item.column))
        return selected
