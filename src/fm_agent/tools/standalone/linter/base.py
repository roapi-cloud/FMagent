"""Base classes for linting in the standalone tool runtime."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass
class LintResult:
    file: str
    line: int
    column: int
    message: str

    def visualize(self, half_window: int = 3) -> str:
        with open(self.file, "r", encoding="utf-8") as handle:
            lines = handle.readlines()

        width = len(str(len(lines)))
        numbered = [f"{idx + 1:>{width}}|{line.rstrip()}" for idx, line in enumerate(lines)]

        line_index = self.line - 1
        start = max(0, line_index - half_window)
        end = min(len(numbered), line_index + half_window + 1)
        window = numbered[start:end]

        indicator = (
            f"{' ' * width} "
            + " " * (self.column)
            + "^ ERROR: "
            + self.message
        )
        if 0 <= line_index - start < len(window):
            highlight_idx = line_index - start
            window[highlight_idx] = window[highlight_idx] + "\n" + indicator
        return "\n".join(window)


class LinterException(Exception):
    pass


class BaseLinter(ABC):
    encoding = "utf-8"

    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        return []

    @abstractmethod
    def lint(self, file_path: str) -> List[LintResult]:
        """Return lint results for *file_path* (which must be absolute)."""
        raise NotImplementedError
