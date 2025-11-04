"""Search-related standalone tools."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Dict, List

from .constants import MAX_LIST_FILES
from .registry import ToolContext, ToolResult, register_tool


@register_tool("search_files_by_keywords")
def search_files_by_keywords(context: ToolContext, params: Dict[str, object]) -> ToolResult:
    """Search files recursively for regex keywords using ripgrep.

    Parameters:
    - ``directory`` (str, optional): directory to search relative to root (default '.')
    - ``keywords`` (list[str] | str, required): list of regex patterns or JSON string of list
    - ``max_results`` (int, optional): max items per keyword (default MAX_LIST_FILES)
    """

    rel_dir = str(params.get("directory", "."))
    raw_keywords = params.get("keywords")
    max_results = params.get("max_results", MAX_LIST_FILES)

    try:
        limit = int(max_results)
        if limit <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return ToolResult(ok=False, error="max_results must be a positive integer")

    if isinstance(raw_keywords, str):
        try:
            raw_keywords = json.loads(raw_keywords)
        except json.JSONDecodeError:
            return ToolResult(ok=False, error="keywords string must be valid JSON list")

    if not isinstance(raw_keywords, list) or not raw_keywords:
        return ToolResult(ok=False, error="keywords must be a non-empty list")

    keywords: List[str] = []
    for idx, keyword in enumerate(raw_keywords):
        if not isinstance(keyword, str):
            return ToolResult(ok=False, error=f"keyword at index {idx} must be a string")
        if len(keyword) < 3:
            return ToolResult(ok=False, error=f"keyword '{keyword}' must be at least 3 characters")
        keywords.append(keyword)

    root = context.root_path.resolve()
    target = (root / rel_dir).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return ToolResult(ok=False, error="Requested directory escapes the root")

    if not target.exists():
        return ToolResult(ok=False, error=f"Directory '{rel_dir}' does not exist")

    results: Dict[str, List[str]] = {}
    rg_available = _has_ripgrep()

    for keyword in keywords:
        matches: List[str] = []
        if rg_available:
            matches.extend(
                _search_with_ripgrep(keyword, target, root, limit)
            )
        else:
            matches.extend(
                _search_with_python(keyword, target, root, limit)
            )
        results[keyword] = matches

    return ToolResult(ok=True, output={"directory": rel_dir, "results": results})


def _has_ripgrep() -> bool:
    try:
        subprocess.run(
            ["rg", "--version"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def _search_with_ripgrep(keyword: str, target: Path, root: Path, limit: int) -> List[str]:
    matches: List[str] = []

    file_list_proc = subprocess.run(
        ["rg", "--files", "-g", f"*{keyword}*", str(target)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if file_list_proc.returncode == 0:
        for line in file_list_proc.stdout.splitlines():
            rel = Path(line).resolve().relative_to(root)
            matches.append(str(rel))
            if len(matches) >= limit:
                return matches

    content_proc = subprocess.run(
        ["rg", "--line-number", keyword, str(target)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if content_proc.returncode in (0, 1):
        for line in content_proc.stdout.splitlines():
            if len(matches) >= limit:
                break
            parts = line.split(":", 2)
            if len(parts) >= 2:
                file_path = Path(parts[0]).resolve()
                try:
                    rel = file_path.relative_to(root)
                except ValueError:
                    continue
                line_no = parts[1]
                entry = f"{rel}: line {line_no}"
                if entry not in matches:
                    matches.append(entry)
    return matches


def _search_with_python(keyword: str, target: Path, root: Path, limit: int) -> List[str]:
    matches: List[str] = []
    lowered = keyword.lower()

    for path in target.rglob("*"):
        if not path.is_file():
            continue

        rel = path.relative_to(root)
        if lowered in path.name.lower():
            matches.append(str(rel))
            if len(matches) >= limit:
                return matches

        try:
            with path.open("r", encoding="utf-8", errors="ignore") as handle:
                for idx, line in enumerate(handle, start=1):
                    if lowered in line.lower():
                        entry = f"{rel}: line {idx}"
                        matches.append(entry)
                        break
        except OSError:
            continue

        if len(matches) >= limit:
            return matches

    return matches
