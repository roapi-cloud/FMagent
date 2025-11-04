"""Python-specific lint helpers."""
from __future__ import annotations

from typing import List

from ...utils import run_shell_local
from ..base import BaseLinter, LintResult


def python_compile_lint(filename: str) -> List[LintResult]:
    try:
        with open(filename, "r", encoding="utf-8") as handle:
            code = handle.read()
        compile(code, filename, "exec")
        return []
    except SyntaxError as error:
        line = getattr(error, "end_lineno", error.lineno) or error.lineno
        column = getattr(error, "end_offset", error.offset) or error.offset or 1
        return [LintResult(file=filename, line=line, column=column, message=error.msg)]


def flake_lint(filename: str) -> List[LintResult]:
    fatal = "F821,F822,F831,E112,E113,E999,E902"
    command = f"flake8 --select={fatal} --isolated {filename}"

    try:
        stdout = run_shell_local(command, truncate_after=None)[1]
    except FileNotFoundError:
        return []

    if not stdout:
        return []

    results: List[LintResult] = []
    for line in stdout.splitlines():
        parts = line.split(":")
        if len(parts) < 4:
            continue
        message = parts[3].strip()
        if len(parts) > 4:
            message += ": " + parts[4].strip()
        try:
            line_no = int(parts[1])
        except ValueError:
            continue
        try:
            column_no = int(parts[2])
        except ValueError:
            column_no = 1
            message = parts[2].strip() + " " + message
        results.append(
            LintResult(file=filename, line=line_no, column=column_no, message=message)
        )
    return results


class PythonLinter(BaseLinter):
    @property
    def supported_extensions(self) -> List[str]:
        return [".py"]

    def lint(self, file_path: str) -> List[LintResult]:
        results = flake_lint(file_path)
        if not results:
            results = python_compile_lint(file_path)
        return results
