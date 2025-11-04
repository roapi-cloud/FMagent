"""Minimal registry for standalone tools.

This module does not depend on LangChain or LangGraph; tools are plain callables
that accept a :class:`ToolContext` and keyword arguments.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable


@dataclass(slots=True)
class ToolContext:
    """Runtime information passed to tools when executed standalone."""

    root_path: Path


@dataclass(slots=True)
class ToolResult:
    """Standard result returned by standalone tools."""

    ok: bool
    output: Any = None
    error: str | None = None


ToolCallable = Callable[[ToolContext, Dict[str, Any]], ToolResult]

_REGISTRY: Dict[str, ToolCallable] = {}


def register_tool(name: str) -> Callable[[ToolCallable], ToolCallable]:
    """Register a tool under *name* using a decorator."""

    def decorator(func: ToolCallable) -> ToolCallable:
        if name in _REGISTRY:
            raise ValueError(f"Tool '{name}' already registered")
        _REGISTRY[name] = func
        return func

    return decorator


def get_tool(name: str) -> ToolCallable:
    try:
        return _REGISTRY[name]
    except KeyError as exc:  # pragma: no cover - defensive
        raise KeyError(f"Tool '{name}' is not registered") from exc


def list_tools() -> Iterable[str]:
    return sorted(_REGISTRY.keys())
