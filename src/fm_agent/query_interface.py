"""Unified Query Interface prototype for FM Agent.

This module defines a minimal abstraction layer that unifies structured code knowledge
(CKG), semantic development knowledge (dev_knowledge), and raw text/regex search
(search_files_by_keywords) under a single service API.

Goals:
- Single entrypoint for query operations across heterogeneous providers
- Structured request/response schemas for downstream agent consumption
- Pluggable providers with capability discovery & ranking
- Future: aggregation, deduplication, hybrid scoring

Status: Prototype v0.1
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Sequence, TYPE_CHECKING
import statistics
import time

# ---------------------------------------------------------------------------
# Request / Result Data Models
# ---------------------------------------------------------------------------

class QueryType(str, Enum):
    CODE_SYMBOL = "code_symbol"           # functions/classes/methods
    CODE_SEMANTIC = "code_semantic"       # higher-level dev knowledge summaries
    PROJECT_KNOWLEDGE = "project_knowledge"  # semantic project-level knowledge
    TEXT_SEARCH = "text_search"           # keyword/regex search across files

class SymbolKind(str, Enum):
    FUNCTION = "function"
    CLASS = "class"
    CLASS_METHOD = "class_method"

@dataclass
class QueryRequest:
    query_type: QueryType
    query: str                                 # identifier / keywords / semantic prompt
    path: Optional[str] = None                 # root codebase (for code/search)
    symbol_kind: Optional[SymbolKind] = None   # for CODE_SYMBOL queries
    top_k: int = 5
    print_body: bool = False                   # for symbol queries
    filters: Dict[str, Any] = field(default_factory=dict)  # extension point
    allow_generate: bool = False               # dev knowledge generation toggle

@dataclass
class QueryItem:
    provider: str              # ckg | dev_knowledge | search
    kind: str                  # symbol/function/class_method/semantic/search_hit
    identifier: str            # symbol name or matched keyword
    score: Optional[float]     # similarity / relevance (if available)
    file_path: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    snippet: Optional[str] = None              # body or line context
    extra: Dict[str, Any] = field(default_factory=dict)

@dataclass
class QueryResult:
    request: QueryRequest
    items: List[QueryItem]
    truncated: bool = False
    warnings: List[str] = field(default_factory=list)
    metrics: Optional[QueryMetrics] = None

@dataclass
class QueryMetrics:
    """Metrics collected during query execution."""
    execution_time: float
    total_providers: int
    providers_used: int
    total_items_raw: int
    total_items_deduplicated: int
    score_stats: Optional[Dict[str, float]] = None
    provider_breakdown: Dict[str, int] = field(default_factory=dict)

    def normalize_scores(self, items: List[QueryItem]) -> List[QueryItem]:
        """Normalize scores across all items to 0-1 range."""
        if not items:
            return items

        scores = [item.score for item in items if item.score is not None]
        if not scores:
            return items

        min_score = min(scores)
        max_score = max(scores)

        # Avoid division by zero
        if max_score == min_score:
            normalized_items = []
            for item in items:
                if item.score is not None:
                    item.score = 1.0  # All scores are the same, set to 1.0
                normalized_items.append(item)
            return normalized_items

        # Normalize scores
        normalized_items = []
        for item in items:
            if item.score is not None:
                normalized_score = (item.score - min_score) / (max_score - min_score)
                item.score = normalized_score
            normalized_items.append(item)

        return normalized_items

    def calculate_score_stats(self, items: List[QueryItem]) -> Dict[str, float]:
        """Calculate statistics for item scores."""
        scores = [item.score for item in items if item.score is not None]
        if not scores:
            return {}

        return {
            'count': len(scores),
            'mean': statistics.mean(scores),
            'median': statistics.median(scores),
            'std': statistics.stdev(scores) if len(scores) > 1 else 0.0,
            'min': min(scores),
            'max': max(scores),
        }

# ---------------------------------------------------------------------------
# Provider Protocol & Implementations (Adapters)
# ---------------------------------------------------------------------------

class QueryProvider(Protocol):
    name: str

    def supports(self, request: QueryRequest) -> bool: ...
    def execute(self, request: QueryRequest) -> Sequence[QueryItem]: ...

# NOTE: We import lazily inside execute to avoid heavy deps during import stage.

class CKGProvider:
    name = "ckg"

    def __init__(self) -> None:
        # Cache tool instances per path to avoid rebuilding DB repeatedly.
        if TYPE_CHECKING:  # pragma: no cover - typing only
            from fm_agent.tools.ckg_tool import CKGTool as _CKGToolType  # type: ignore
            self._tool_cache: dict[str, _CKGToolType] = {}
        else:
            self._tool_cache: dict[str, Any] = {}

    def supports(self, request: QueryRequest) -> bool:
        return request.query_type == QueryType.CODE_SYMBOL and request.symbol_kind in {
            SymbolKind.FUNCTION, SymbolKind.CLASS, SymbolKind.CLASS_METHOD
        }

    def execute(self, request: QueryRequest) -> Sequence[QueryItem]:
        from fm_agent.tools.ckg_tool import CKGTool, CKGToolCommands  # local import
        if not request.path:
            return []
        # Reuse tool per path
        tool = self._tool_cache.get(request.path)
        if tool is None:
            tool = CKGTool()
            self._tool_cache[request.path] = tool
        command_map = {
            SymbolKind.FUNCTION: "search_function",
            SymbolKind.CLASS: "search_class",
            SymbolKind.CLASS_METHOD: "search_class_method",
        }
        command = command_map.get(request.symbol_kind)  # type: ignore
        if command not in CKGToolCommands:
            return []
        # Build arguments
        args = {
            "command": command,
            "path": request.path,
            "identifier": request.query,
            "print_body": request.print_body,
            "output_format": "json",
        }
        result = tool.run(args)  # synchronous wrapper around async
        if result.error:
            return [
                QueryItem(
                    provider=self.name,
                    kind=str(request.symbol_kind or "symbol"),
                    identifier=request.query,
                    score=None,
                    extra={"error": result.error},
                )
            ]
        # Parse JSON structured entries
        import json
        try:
            data = json.loads(result.output) if result.output else []
        except json.JSONDecodeError:
            return [QueryItem(provider=self.name, kind="error", identifier=request.query, score=None, extra={"error": "Failed to parse JSON output"})]
        items: List[QueryItem] = []
        if not data:
            # Graceful not-found: return empty list (caller may decide fallback)
            return items
        for entry in data:
            items.append(
                QueryItem(
                    provider=self.name,
                    kind=entry.get("kind", str(request.symbol_kind.value if request.symbol_kind else "symbol")),
                    identifier=entry.get("identifier", request.query),
                    score=None,
                    file_path=entry.get("file_path"),
                    start_line=entry.get("start_line"),
                    end_line=entry.get("end_line"),
                    snippet=entry.get("body") if request.print_body else None,
                    extra={k: v for k, v in entry.items() if k not in {"kind", "identifier", "file_path", "start_line", "end_line", "body"}},
                )
            )
        return items

class DevKnowledgeProvider:
    name = "dev_knowledge"

    def supports(self, request: QueryRequest) -> bool:
        return request.query_type == QueryType.CODE_SEMANTIC

    def execute(self, request: QueryRequest) -> Sequence[QueryItem]:
        from fm_agent.tools.standalone.dev_knowledge import dev_knowledge_fetch  # local import
        # Map query string to instance_id (prototype assumption)
        params = {
            "instance_id": request.query,
            "role": request.filters.get("role", "decoder"),
            "top_n": request.top_k,
            "allow_generate": request.allow_generate,
            "guiding_questions": request.filters.get("guiding_questions", False),
        }
        # Build fake ToolContext minimal stub
        from fm_agent.tools.standalone.registry import ToolContext
        context = ToolContext(root_path=Path(request.path or "."))
        result = dev_knowledge_fetch(context, params)
        if result.error or not result.ok:
            return [QueryItem(provider=self.name, kind="semantic", identifier=request.query, score=None, extra={"error": result.error})]
        payload = result.output
        if not isinstance(payload, dict):
            return []
        issue = payload.get("source_issue") or {}
        item = QueryItem(
            provider=self.name,
            kind="semantic",
            identifier=str(issue.get("issue_id", request.query)),
            score=issue.get("relevance_score"),
            snippet=payload.get("dev_knowledge"),
            extra={
                "repo": issue.get("repo"),
                "knowledge_source": payload.get("knowledge_source"),
                "guiding_questions": payload.get("guiding_questions"),
            },
        )
        return [item]

class ProjectKnowledgeProvider:
    name = "project_knowledge"

    def supports(self, request: QueryRequest) -> bool:
        return request.query_type == QueryType.PROJECT_KNOWLEDGE

    def execute(self, request: QueryRequest) -> Sequence[QueryItem]:
        from fm_agent.tools.standalone.knowledge_tools import search_project_knowledge
        from fm_agent.tools.standalone.registry import ToolContext
        if not request.path:
            return []
        context = ToolContext(root_path=Path(request.path))
        params = {
            "query": request.query,
            "top_k": request.top_k,
            "min_score": request.filters.get("min_score", 0.05),
            "include_content": request.filters.get("include_content", True),
            "max_chars": request.filters.get("max_chars", 1000),
            "patterns": request.filters.get("patterns"),
            "chunk_size": request.filters.get("chunk_size", 1000),
            "chunk_overlap": request.filters.get("chunk_overlap", 200),
            "max_files": request.filters.get("max_files"),
            "max_file_size": request.filters.get("max_file_size"),
            "force_rebuild": request.filters.get("force_rebuild", False),
        }
        result = search_project_knowledge(context, params)
        if result.error or not result.ok:
            return [QueryItem(provider=self.name, kind="semantic_chunk", identifier=request.query, score=None, extra={"error": result.error})]
        output = result.output or {}
        results = output.get("results", [])
        items: List[QueryItem] = []
        for match in results:
            items.append(QueryItem(
                provider=self.name,
                kind="semantic_chunk",
                identifier=request.query,
                score=match.get("score"),
                file_path=match.get("path"),
                start_line=match.get("start_line"),
                end_line=match.get("end_line"),
                snippet=match.get("content"),
                extra={
                    "index_stats": output.get("index"),
                }
            ))
        return items

class TextSearchProvider:
    name = "search"

    def supports(self, request: QueryRequest) -> bool:
        return request.query_type == QueryType.TEXT_SEARCH

    def execute(self, request: QueryRequest) -> Sequence[QueryItem]:
        from fm_agent.tools.standalone.search import search_files_by_keywords
        from fm_agent.tools.standalone.registry import ToolContext
        if not request.path:
            return []
        context = ToolContext(root_path=Path(request.path))
        params = {
            "directory": ".",
            "keywords": [request.query],
            "max_results": request.top_k,
        }
        result = search_files_by_keywords(context, params)
        if result.error or not result.ok:
            return [QueryItem(provider=self.name, kind="search_hit", identifier=request.query, score=None, extra={"error": result.error})]
        output = result.output or {}
        matches = output.get("results", {}).get(request.query, [])
        items: List[QueryItem] = []
        for match in matches:
            if ": line " in match:
                file_part, line_part = match.split(": line ", 1)
                line_no = int(line_part)
                items.append(QueryItem(provider=self.name, kind="search_hit", identifier=request.query, score=None, file_path=file_part, start_line=line_no, end_line=line_no, snippet=None))
            else:
                items.append(QueryItem(provider=self.name, kind="search_hit", identifier=request.query, score=None, file_path=match))
        return items

# ---------------------------------------------------------------------------
# Unified Service
# ---------------------------------------------------------------------------

class QueryService:
    def __init__(self, providers: Optional[Sequence[QueryProvider]] = None) -> None:
        self._providers: List[QueryProvider] = list(providers) if providers else [
            CKGProvider(), DevKnowledgeProvider(), ProjectKnowledgeProvider(), TextSearchProvider()
        ]

    def query(self, request: QueryRequest) -> QueryResult:
        start_time = time.time()

        supported = [p for p in self._providers if p.supports(request)]
        if not supported:
            execution_time = time.time() - start_time
            result = QueryResult(request=request, items=[], warnings=[f"No providers for query_type={request.query_type}"])
            result.metrics = QueryMetrics(
                execution_time=execution_time,
                total_providers=len(self._providers),
                providers_used=0,
                total_items_raw=0,
                total_items_deduplicated=0,
            )
            return result

        all_items: List[QueryItem] = []
        provider_breakdown = {}

        for provider in supported:
            try:
                items = provider.execute(request)
                item_count = len(items)
                all_items.extend(items)
                provider_breakdown[provider.name] = item_count
            except Exception as exc:  # defensive
                all_items.append(QueryItem(provider=provider.name, kind="error", identifier=request.query, score=None, extra={"exception": str(exc)}))
                provider_breakdown[provider.name] = 1  # Error item counts as 1

        total_items_raw = len(all_items)

        # Sort by score (descending) and deduplicate
        scored_items = [item for item in all_items if item.score is not None]
        unscored_items = [item for item in all_items if item.score is None]

        # Sort scored items by score descending
        scored_items.sort(key=lambda x: x.score or 0, reverse=True)

        # Simple deduplication based on file_path + start_line + end_line
        seen_locations = set()
        deduplicated_items = []

        for item in scored_items + unscored_items:
            location_key = (item.file_path, item.start_line, item.end_line)
            if location_key not in seen_locations or location_key == (None, None, None):
                deduplicated_items.append(item)
                if location_key != (None, None, None):
                    seen_locations.add(location_key)

        # Apply score normalization if enabled
        if request.filters.get('normalize_scores', True):
            metrics_helper = QueryMetrics(0, 0, 0, 0, 0)  # Dummy instance for normalization
            deduplicated_items = metrics_helper.normalize_scores(deduplicated_items)

        # Truncate if needed
        MAX_ITEMS = 256
        truncated = len(deduplicated_items) > MAX_ITEMS
        if truncated:
            deduplicated_items = deduplicated_items[:MAX_ITEMS]

        execution_time = time.time() - start_time

        # Calculate final metrics
        metrics = QueryMetrics(
            execution_time=execution_time,
            total_providers=len(self._providers),
            providers_used=len(supported),
            total_items_raw=total_items_raw,
            total_items_deduplicated=len(deduplicated_items),
            provider_breakdown=provider_breakdown,
        )

        # Calculate score statistics
        if deduplicated_items:
            metrics.score_stats = metrics.calculate_score_stats(deduplicated_items)

        result = QueryResult(request=request, items=deduplicated_items, truncated=truncated)
        result.metrics = metrics
        return result

# ---------------------------------------------------------------------------
# Convenience function for external callers
# ---------------------------------------------------------------------------

def unified_query(query: str, *, query_type: QueryType, path: Optional[str] = None, symbol_kind: Optional[SymbolKind] = None, top_k: int = 5, print_body: bool = False, filters: Optional[Dict[str, Any]] = None, allow_generate: bool = False) -> QueryResult:
    service = QueryService()
    req = QueryRequest(query_type=query_type, query=query, path=path, symbol_kind=symbol_kind, top_k=top_k, print_body=print_body, filters=filters or {}, allow_generate=allow_generate)
    return service.query(req)

# ---------------------------------------------------------------------------
# (Optional) integration hook stub for store.py (future)
# ---------------------------------------------------------------------------

class StoreQueryMixin:
    """Mixin to add unified query capabilities to a store implementation.

    Example usage:
        class CandidateStoreWithQuery(InMemoryCandidateStore, StoreQueryMixin):
            pass

        store = CandidateStoreWithQuery()
        result = store.unified_query_symbols("MyClass", path="./repo", kind=SymbolKind.CLASS)
    """

    def unified_query_symbols(self, identifier: str, *, path: str, kind: SymbolKind, print_body: bool = False, top_k: int = 5) -> QueryResult:
        return unified_query(identifier, query_type=QueryType.CODE_SYMBOL, path=path, symbol_kind=kind, print_body=print_body, top_k=top_k)

    def unified_search_text(self, keyword: str, *, path: str, top_k: int = 10) -> QueryResult:
        return unified_query(keyword, query_type=QueryType.TEXT_SEARCH, path=path, top_k=top_k)

    def unified_dev_knowledge(self, instance_id: str, *, path: Optional[str] = None, role: str = "decoder", allow_generate: bool = False) -> QueryResult:
        return unified_query(instance_id, query_type=QueryType.CODE_SEMANTIC, path=path, filters={"role": role}, allow_generate=allow_generate)

    def unified_project_knowledge(self, query: str, *, path: str, top_k: int = 5, min_score: float = 0.05, include_content: bool = True) -> QueryResult:
        return unified_query(query, query_type=QueryType.PROJECT_KNOWLEDGE, path=path, top_k=top_k, filters={"min_score": min_score, "include_content": include_content})
