"""Compatibility layer for tree-sitter parsers."""
from __future__ import annotations

import importlib
from typing import Dict

try:
    from tree_sitter import Language, Parser  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover
    Language = None  # type: ignore[assignment]
    Parser = None  # type: ignore[assignment]

_LANGUAGE_CACHE: Dict[str, object] = {}


def get_parser(language: str):  # type: ignore[override]
    if Language is None or Parser is None:
        raise ModuleNotFoundError("tree_sitter is not installed")

    if language not in _LANGUAGE_CACHE:
        module_name = f"tree_sitter_{language}"
        module = importlib.import_module(module_name)
        _LANGUAGE_CACHE[language] = Language(module.language())  # type: ignore[misc]
    parser = Parser()  # type: ignore[misc]
    parser.set_language(_LANGUAGE_CACHE[language])  # type: ignore[arg-type]
    return parser
