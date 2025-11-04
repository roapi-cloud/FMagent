"""Command-line runner for standalone tools."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

from . import ToolContext, ToolResult, get_tool, list_tools


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run standalone FM Agent tools")
    parser.add_argument("--tool", required=True, help="Name of the tool to invoke")
    parser.add_argument(
        "--root",
        default=".",
        help="Project root directory (defaults to current working directory)",
    )
    parser.add_argument(
        "--params",
        default="{}",
        help="JSON string with keyword arguments passed to the tool",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    try:
        params: Dict[str, Any] = json.loads(args.params)
        if not isinstance(params, dict):
            raise ValueError("params must decode to an object")
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": f"Invalid params: {exc}"}), file=sys.stderr)
        return 2

    root_path = Path(args.root).resolve()
    if not root_path.exists():
        print(json.dumps({"ok": False, "error": f"Root path '{root_path}' does not exist"}), file=sys.stderr)
        return 2

    try:
        tool = get_tool(args.tool)
    except KeyError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"{exc}. Available tools: {', '.join(list_tools()) or 'none'}",
                }
            ),
            file=sys.stderr,
        )
        return 2

    context = ToolContext(root_path=root_path)
    result: ToolResult = tool(context, params)
    payload = {
        "ok": result.ok,
        "output": result.output,
        "error": result.error,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if result.ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
