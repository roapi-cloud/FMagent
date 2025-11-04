"""Standalone knowledge base tools."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from .constants import FILE_CONTENT_TRUNCATED_NOTICE
from .project_knowledge import (
    CHUNK_OVERLAP_DEFAULT,
    CHUNK_SIZE_DEFAULT,
    DEFAULT_PATTERNS,
    MAX_FILE_SIZE_BYTES,
    ProjectKnowledgeIndex,
    ensure_index,
)
from .registry import ToolContext, ToolResult, register_tool
from .utils import maybe_truncate


def _parse_patterns(raw: Any) -> Optional[List[str]]:
    if raw is None:
        return None
    if isinstance(raw, str):
        items = [part.strip() for part in raw.split(",") if part.strip()]
        return items or None
    if isinstance(raw, Sequence):
        items = []
        for item in raw:
            text = str(item).strip()
            if text:
                items.append(text)
        return items or None
    raise ValueError("patterns must be a list of strings or comma-separated string")


def _parse_positive_int(value: Any, default: int, *, name: str, minimum: int = 1) -> int:
    if value is None:
        return default
    try:
        val = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an integer")
    if val < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return val


def _parse_optional_int(value: Any, *, name: str, minimum: int = 1) -> Optional[int]:
    if value is None:
        return None
    try:
        val = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an integer")
    if val < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return val


def _parse_float(value: Any, default: float, *, name: str, minimum: float = 0.0, maximum: float = 1.0) -> float:
    if value is None:
        return default
    try:
        val = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number")
    if val < minimum or val > maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return val


def _parse_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes", "y"}:
            return True
        if lowered in {"false", "0", "no", "n"}:
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def _index_stats(index: ProjectKnowledgeIndex, rebuilt: bool) -> Dict[str, Any]:
    try:
        rel_cache = str(index.cache_dir.relative_to(index.root))
    except ValueError:
        rel_cache = str(index.cache_dir)
    meta = index.meta
    return {
        "rebuilt": rebuilt,
        "files_indexed": index.num_files,
        "chunks": index.num_chunks,
        "patterns": meta.get("patterns"),
        "chunk_size": meta.get("chunk_size"),
        "chunk_overlap": meta.get("chunk_overlap"),
        "generated_at": meta.get("generated_at"),
        "cache_dir": rel_cache,
    }


@register_tool("build_project_knowledge")
def build_project_knowledge(context: ToolContext, params: Dict[str, Any]) -> ToolResult:
    try:
        patterns = _parse_patterns(params.get("patterns"))
        chunk_size = _parse_positive_int(params.get("chunk_size"), CHUNK_SIZE_DEFAULT, name="chunk_size", minimum=10)
        chunk_overlap = _parse_positive_int(params.get("chunk_overlap"), CHUNK_OVERLAP_DEFAULT, name="chunk_overlap", minimum=0)
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        max_files = _parse_optional_int(params.get("max_files"), name="max_files")
        max_file_size = _parse_positive_int(params.get("max_file_size"), MAX_FILE_SIZE_BYTES, name="max_file_size", minimum=1)
        force_rebuild = _parse_bool(params.get("force_rebuild"), default=False)
    except ValueError as exc:
        return ToolResult(ok=False, error=str(exc))

    patterns_to_use = patterns or list(DEFAULT_PATTERNS)

    index, rebuilt = ensure_index(
        context.root_path,
        patterns=patterns_to_use,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        max_files=max_files,
        max_file_size=max_file_size,
        force_rebuild=force_rebuild,
    )

    return ToolResult(ok=True, output=_index_stats(index, rebuilt))


@register_tool("search_project_knowledge")
def search_project_knowledge(context: ToolContext, params: Dict[str, Any]) -> ToolResult:
    query = params.get("query")
    if not isinstance(query, str) or not query.strip():
        return ToolResult(ok=False, error="query must be a non-empty string")

    try:
        patterns = _parse_patterns(params.get("patterns"))
        chunk_size = _parse_positive_int(params.get("chunk_size"), CHUNK_SIZE_DEFAULT, name="chunk_size", minimum=10)
        chunk_overlap = _parse_positive_int(params.get("chunk_overlap"), CHUNK_OVERLAP_DEFAULT, name="chunk_overlap", minimum=0)
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        max_files = _parse_optional_int(params.get("max_files"), name="max_files")
        max_file_size = _parse_positive_int(params.get("max_file_size"), MAX_FILE_SIZE_BYTES, name="max_file_size", minimum=1)
        force_rebuild = _parse_bool(params.get("force_rebuild"), default=False)
        top_k = _parse_positive_int(params.get("top_k"), 5, name="top_k", minimum=1)
        min_score = _parse_float(params.get("min_score"), 0.05, name="min_score", minimum=0.0, maximum=1.0)
        include_content = _parse_bool(params.get("include_content"), default=True)
        max_chars = _parse_positive_int(params.get("max_chars"), 1000, name="max_chars", minimum=100)
    except ValueError as exc:
        return ToolResult(ok=False, error=str(exc))

    patterns_to_use = patterns or list(DEFAULT_PATTERNS)

    index, rebuilt = ensure_index(
        context.root_path,
        patterns=patterns_to_use,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        max_files=max_files,
        max_file_size=max_file_size,
        force_rebuild=force_rebuild,
    )

    results = index.search(query.strip(), top_k=top_k, min_score=min_score)
    formatted: List[Dict[str, Any]] = []
    for result in results:
        chunk = result.chunk
        item: Dict[str, Any] = {
            "path": chunk.path,
            "start_line": chunk.start_line,
            "end_line": chunk.end_line,
            "score": round(result.score, 4),
        }
        if include_content:
            item["content"] = maybe_truncate(
                chunk.content,
                truncate_after=max_chars,
                truncate_notice=FILE_CONTENT_TRUNCATED_NOTICE,
            )
        formatted.append(item)

    payload = {
        "query": query,
        "results": formatted,
        "index": _index_stats(index, rebuilt),
    }
    return ToolResult(ok=True, output=payload)
