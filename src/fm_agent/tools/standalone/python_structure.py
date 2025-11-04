"""Python source outline tool for the standalone runtime."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List

from .constants import MAX_RESPONSE_LEN_CHAR
from .registry import ToolContext, ToolResult, register_tool
from .utils import maybe_truncate


@register_tool("view_python_structure")
def view_python_structure(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    """Return a textual outline of classes and functions within a Python file."""

    raw_path = params.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        return ToolResult(ok=False, error="path must be a non-empty string")

    if not raw_path.endswith(".py"):
        return ToolResult(ok=False, error="Only Python files (*.py) are supported")

    root = context.root_path.resolve()
    target = (root / raw_path).resolve()

    try:
        target.relative_to(root)
    except ValueError:
        return ToolResult(ok=False, error="Requested file escapes the root directory")

    if not target.exists():
        return ToolResult(ok=False, error=f"File '{raw_path}' does not exist")
    if not target.is_file():
        return ToolResult(ok=False, error=f"'{raw_path}' is not a file")

    try:
        source = target.read_text(encoding="utf-8")
    except OSError as exc:
        return ToolResult(ok=False, error=f"Unable to read file: {exc}")

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return ToolResult(
            ok=False,
            error=(
                "Unable to parse Python file: "
                f"syntax error at line {exc.lineno}, column {exc.offset}: {exc.msg}"
            ),
        )

    lines: List[str] = []

    for node in tree.body:
        lines.extend(_format_top_level_node(node))

    outline = "\n".join(lines).strip()
    truncated = maybe_truncate(outline, truncate_after=MAX_RESPONSE_LEN_CHAR)
    return ToolResult(ok=True, output={"path": raw_path, "outline": truncated})


def _format_top_level_node(node: ast.AST) -> List[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return _describe_function(node)
    if isinstance(node, ast.ClassDef):
        return _describe_class(node)
    return []


def _describe_function(node: ast.AST) -> List[str]:
    assert isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    args = _format_arguments(node.args)
    label = "Async Function" if isinstance(node, ast.AsyncFunctionDef) else "Function"
    header = f"{label}: {node.name}({args}) (line {node.lineno})"
    doc_line = _format_docstring(ast.get_docstring(node))
    lines = [header]
    if doc_line:
        lines.append(doc_line)
    return lines


def _describe_class(node: ast.ClassDef) -> List[str]:
    bases = [ast.unparse(base) if hasattr(ast, "unparse") else _fallback_unparse(base) for base in node.bases]
    base_clause = f"({', '.join(bases)})" if bases else ""
    header = f"Class: {node.name}{base_clause} (line {node.lineno})"
    doc_line = _format_docstring(ast.get_docstring(node))

    lines: List[str] = [header]
    if doc_line:
        lines.append(doc_line)

    for child in node.body:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = _format_arguments(child.args)
            label = "Method" if isinstance(child, ast.FunctionDef) else "Async Method"
            method_header = f"-- {label}: {child.name}({args}) (line {child.lineno})"
            lines.append(method_header)
            doc = _format_docstring(ast.get_docstring(child))
            if doc:
                lines.append(f"---- {doc}")

    return lines


def _format_arguments(args: ast.arguments) -> str:
    parts: List[str] = []

    def fmt(arg: ast.arg) -> str:
        return arg.arg

    # Positional-only args (Python 3.8+)
    for arg in getattr(args, "posonlyargs", []):
        parts.append(fmt(arg))

    if getattr(args, "posonlyargs", []):
        parts.append("/")

    for arg in args.args:
        parts.append(fmt(arg))

    if args.vararg:
        parts.append(f"*{fmt(args.vararg)}")

    if args.kwonlyargs:
        if not args.vararg:
            parts.append("*")
        parts.extend(fmt(arg) for arg in args.kwonlyargs)

    if args.kwarg:
        parts.append(f"**{fmt(args.kwarg)}")

    return ", ".join(parts)


def _format_docstring(doc: str | None) -> str | None:
    if not doc:
        return None
    single_line = " ".join(doc.strip().split())
    return f"Doc: {single_line}"


def _fallback_unparse(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_fallback_unparse(node.value)}.{node.attr}"
    if isinstance(node, ast.Subscript):
        return f"{_fallback_unparse(node.value)}[{_fallback_unparse(node.slice)}]"
    return "..."
