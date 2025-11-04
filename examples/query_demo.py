"""Demonstration of unified query interface and candidate ingestion.

Run:
    PYTHONPATH=src python examples/query_demo.py
"""
from __future__ import annotations

from fm_agent.query_interface import unified_query, QueryType, SymbolKind
from fm_agent.store import CandidateStoreWithQuery


def demo_symbol_query(store: CandidateStoreWithQuery):
    print("=== Symbol Query (class) ===")
    result = store.unified_query_symbols("InMemoryCandidateStore", path="./src/fm_agent", kind=SymbolKind.CLASS, print_body=False)
    for item in result.items[:3]:
        print(f"[SYMBOL] {item.file_path}:{item.start_line}-{item.end_line} kind={item.kind}")
    ingested = store.ingest_query_result(result)
    print(f"Ingested {len(ingested)} candidates (post-dedup).\n")


def demo_text_search(store: CandidateStoreWithQuery):
    print("=== Text Search (keyword) ===")
    result = store.unified_search_text("QueryService", path="./src/fm_agent")
    for item in result.items[:5]:
        loc = f"{item.file_path}:{item.start_line}" if item.start_line else item.file_path
        print(f"[SEARCH] {loc}")
    ingested = store.ingest_query_result(result)
    print(f"Ingested {len(ingested)} candidates (post-dedup).\n")


def demo_dev_knowledge(store: CandidateStoreWithQuery):
    print("=== Dev Knowledge (instance id prototype) ===")
    # Using a placeholder instance_id; will produce 'not_found' unless dataset present.
    result = store.unified_dev_knowledge("demo-repo-0000-1", role="decoder", allow_generate=False)
    if result.items:
        item = result.items[0]
        snippet_preview = (item.snippet or "")[:200].replace("\n", " ")
        print(f"[DEV_KNOWLEDGE] id={item.identifier} score={item.score} snippet_preview={snippet_preview}")
    ingested = store.ingest_query_result(result, score_from="relevance_score")
    print(f"Ingested {len(ingested)} candidates (post-dedup).\n")


def main():
    store = CandidateStoreWithQuery()
    demo_symbol_query(store)
    demo_text_search(store)
    demo_dev_knowledge(store)
    print("=== Top candidates (by score if available) ===")
    for c in store.topk(5):
        print(f"Candidate {c.id} score={c.score} kind={c.metadata.get('kind')} file={c.metadata.get('file_path')} identifier={c.metadata.get('identifier')}")


if __name__ == "__main__":
    main()
