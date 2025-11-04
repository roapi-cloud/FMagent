"""Tree-sitter based syntax linting (optional dependency)."""
from __future__ import annotations

import importlib
from typing import List

from builtins import FutureWarning

from ..base import BaseLinter, LintResult

_warnings = importlib.import_module("warnings")

try:  # pragma: no cover - optional dependency resolution
    _grep_ast = importlib.import_module("grep_ast")
    _grep_ast_parsers = importlib.import_module("grep_ast.parsers")
    _treesitter_compat = importlib.import_module(
        "fm_agent.tools.standalone.linter.impl.treesitter_compat"
    )
    filename_to_lang = getattr(_grep_ast, "filename_to_lang")
    PARSERS = getattr(_grep_ast_parsers, "PARSERS")
    get_parser = getattr(_treesitter_compat, "get_parser")
    _warnings.simplefilter("ignore", category=FutureWarning)
    _HAS_TREE_SITTER = True
except ModuleNotFoundError:  # pragma: no cover
    filename_to_lang = None
    PARSERS = {}
    get_parser = None
    _HAS_TREE_SITTER = False


def _traverse(node) -> List[tuple[int, int, str]]:
    errors = []
    if node.type == "ERROR" or node.is_missing:
        line_no = node.start_point[0] + 1
        col_no = node.start_point[1] + 1
        msg = "Missing node" if node.is_missing else "Syntax error"
        errors.append((line_no, col_no, msg))
    for child in node.children:
        errors.extend(_traverse(child))
    return errors


class TreesitterBasicLinter(BaseLinter):
    @property
    def supported_extensions(self) -> List[str]:
        if not _HAS_TREE_SITTER:
            return []
        return list(PARSERS.keys())

    def lint(self, file_path: str) -> List[LintResult]:
        if not _HAS_TREE_SITTER or filename_to_lang is None or get_parser is None:
            return []

        language = filename_to_lang(file_path)
        if not language:
            return []
        parser = get_parser(language)
        with open(file_path, "r", encoding="utf-8") as handle:
            code = handle.read()
        tree = parser.parse(code.encode("utf-8"))
        errors = _traverse(tree.root_node)
        return [LintResult(file=file_path, line=line, column=col, message=msg) for line, col, msg in errors]
