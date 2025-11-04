"""Git-related standalone tools."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Dict, List, Sequence

from .constants import MAX_RESPONSE_LEN_CHAR
from .registry import ToolContext, ToolResult, register_tool
from .utils import maybe_truncate


@register_tool("git_diff")
def git_diff(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    """Return the repository diff, optionally restricted to staged changes or paths."""

    root = context.root_path.resolve()

    staged = bool(params.get("staged", False))
    truncate_after = params.get("max_chars", MAX_RESPONSE_LEN_CHAR)
    try:
        truncate_limit = None if truncate_after is None else int(truncate_after)
        if isinstance(truncate_limit, int) and truncate_limit <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return ToolResult(ok=False, error="max_chars must be a positive integer or null")

    paths_param = params.get("paths") or params.get("path")
    pathspec: Sequence[str]
    if paths_param is None:
        pathspec = []
    elif isinstance(paths_param, str):
        pathspec = [paths_param]
    elif isinstance(paths_param, Sequence):
        try:
            pathspec = [str(p) for p in paths_param]
        except Exception as exc:
            return ToolResult(ok=False, error=f"Invalid paths parameter: {exc}")
    else:
        return ToolResult(ok=False, error="paths must be a string or list of strings")

    output_path_param = params.get("output_path")
    if output_path_param is not None and not isinstance(output_path_param, str):
        return ToolResult(ok=False, error="output_path must be a string if provided")

    command: List[str] = ["git", "-C", str(root), "diff", "--no-color"]
    if staged:
        command.append("--staged")
    command.extend(pathspec)

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if result.returncode not in (0, 1):
        return ToolResult(ok=False, error=result.stderr.strip() or "git diff failed")

    diff_text = result.stdout
    has_changes = bool(diff_text.strip())

    if output_path_param:
        try:
            dest = (root / output_path_param).resolve()
            dest.relative_to(root)
        except ValueError:
            return ToolResult(ok=False, error="output_path must stay within the project root")

        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(diff_text, encoding="utf-8")
        saved_to = str(dest.relative_to(root))
    else:
        saved_to = None

    truncated_diff = maybe_truncate(diff_text, truncate_after=truncate_limit)
    truncated = truncate_limit is not None and len(diff_text) > truncate_limit

    output = {
        "staged": staged,
        "paths": list(pathspec),
        "has_changes": has_changes,
        "diff": truncated_diff,
        "truncated": truncated,
    }
    if saved_to:
        output["saved_to"] = saved_to

    if not has_changes:
        output["message"] = "No changes to display"

    return ToolResult(ok=True, output=output)
