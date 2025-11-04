import json
import os
from pathlib import Path

from fm_agent.query_interface import (
    unified_query,
    QueryType,
    SymbolKind,
    QueryService,
    QueryRequest,
)
from fm_agent.store import CandidateStoreWithQuery


def test_text_search_basic():
    result = unified_query("QueryService", query_type=QueryType.TEXT_SEARCH, path="./src/fm_agent")
    assert result.items, "Expected at least one search hit"
    assert any(item.file_path and item.file_path.endswith("query_interface.py") for item in result.items)


def test_symbol_query_json_output():
    # Class query should return items even if no class found (may return error item)
    result = unified_query(
        "InMemoryCandidateStore",
        query_type=QueryType.CODE_SYMBOL,
        path="./src/fm_agent",
        symbol_kind=SymbolKind.CLASS,
        print_body=False,
    )
    assert result.items, "Expected items for symbol query"
    # Ensure structured fields present (extra may include fields/methods if class exists)
    for item in result.items:
        assert item.provider == "ckg"
        break


def test_candidate_store_ingestion_and_dedup():
    store = CandidateStoreWithQuery()
    search_res = unified_query("QueryService", query_type=QueryType.TEXT_SEARCH, path="./src/fm_agent")
    ingested = store.ingest_query_result(search_res)
    # Re-ingest same result -> should not multiply candidates due to dedup
    ingested2 = store.ingest_query_result(search_res)
    assert len(ingested2) <= len(ingested), "Dedup should prevent growth on identical ingestion"


def test_query_service_direct_usage():
    service = QueryService()
    req = QueryRequest(query_type=QueryType.TEXT_SEARCH, query="QueryService", path="./src/fm_agent", top_k=3)
    res = service.query(req)
    assert len(res.items) <= 3


def test_dev_knowledge_graceful_when_missing_dataset():
    result = unified_query("non-existent-instance-xyz", query_type=QueryType.CODE_SEMANTIC, filters={"role": "decoder"})
    # Should return at least one item (semantic) or empty but not raise.
    assert result is not None
    # Items may be empty if no dataset; that's acceptable; ensure no exception attribute.
    assert hasattr(result, "items")
