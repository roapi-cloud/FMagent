#!/usr/bin/env python3
"""
FM Agent Vector Search Tool Example

This example demonstrates how to use the VectorSearchTool for semantic
similarity search using ChromaDB as the backend.
"""

import asyncio
import sys
import numpy as np
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.tools.vector_tool import VectorSearchTool


async def vector_search_example():
    """Demonstrate vector search functionality."""

    print("🔍 FM Agent Vector Search Example")
    print("=" * 50)

    # Initialize the vector search tool
    tool = VectorSearchTool(persist_directory="./data/vectors")

    # Example 1: Add vector entries
    print("\n📝 Adding vector entries...")

    # Sample code snippets and their embeddings (simplified - in practice you'd use a real embedding model)
    code_entries = [
        {
            "id": "python_list_comprehension",
            "content": "Python list comprehension: [x**2 for x in range(10) if x % 2 == 0]",
            "vector": np.random.rand(384).tolist(),  # Simulated embedding
            "metadata": {"language": "python", "topic": "list_comprehension", "difficulty": "beginner"}
        },
        {
            "id": "javascript_async_await",
            "content": "JavaScript async/await: async function fetchData() { const data = await fetch(url); return data.json(); }",
            "vector": np.random.rand(384).tolist(),
            "metadata": {"language": "javascript", "topic": "async_await", "difficulty": "intermediate"}
        },
        {
            "id": "sql_join_query",
            "content": "SQL JOIN: SELECT u.name, o.total FROM users u INNER JOIN orders o ON u.id = o.user_id WHERE o.total > 100",
            "vector": np.random.rand(384).tolist(),
            "metadata": {"language": "sql", "topic": "join", "difficulty": "intermediate"}
        },
        {
            "id": "react_component",
            "content": "React functional component: const Button = ({children, onClick}) => <button onClick={onClick}>{children}</button>",
            "vector": np.random.rand(384).tolist(),
            "metadata": {"language": "javascript", "topic": "react", "difficulty": "intermediate"}
        },
        {
            "id": "python_decorator",
            "content": "Python decorator: def timing_decorator(func): @wraps(func) def wrapper(*args, **kwargs): start = time.time(); result = func(*args, **kwargs); print(f'{func.__name__} took {time.time() - start:.2f}s'); return result; return wrapper",
            "vector": np.random.rand(384).tolist(),
            "metadata": {"language": "python", "topic": "decorator", "difficulty": "advanced"}
        }
    ]

    # Add entries one by one
    for entry in code_entries:
        result = await tool.execute({
            "command": "add_entry",
            "entry_id": entry["id"],
            "content": entry["content"],
            "vector": entry["vector"],
            "metadata": entry["metadata"]
        })

        if result.error_code == 0:
            print(f"✅ Added entry: {entry['id']}")
        else:
            print(f"❌ Failed to add entry {entry['id']}: {result.error}")

    # Example 2: Count entries
    print("\n🔢 Counting total entries...")
    count_result = await tool.execute({
        "command": "count_entries"
    })

    if count_result.error_code == 0:
        print(f"Total entries in collection: {count_result.output.split(': ')[1]}")
    else:
        print(f"Failed to count entries: {count_result.error}")

    # Example 3: Search for similar content
    print("\n🎯 Searching for Python-related content...")

    # Create a query vector (in practice, this would be from embedding a query)
    query_vector = np.random.rand(384).tolist()

    search_result = await tool.execute({
        "command": "search_similar",
        "query_vector": query_vector,
        "limit": 3
    })

    if search_result.error_code == 0:
        print("Similar entries found:")
        lines = search_result.output.strip().split('\n')
        for line in lines[1:]:  # Skip header
            if line.strip():
                print(f"  {line}")
    else:
        print(f"Search failed: {search_result.error}")

    # Example 4: Get a specific entry
    print("\n📖 Retrieving specific entry...")
    get_result = await tool.execute({
        "command": "get_entry",
        "entry_id": "python_list_comprehension"
    })

    if get_result.error_code == 0:
        print("Entry details:")
        print(get_result.output)
    else:
        print(f"Failed to get entry: {get_result.error}")

    # Example 5: Add batch entries
    print("\n📦 Adding batch entries...")
    batch_entries = [
        {
            "id": "batch_entry_1",
            "content": "Dockerfile example: FROM python:3.9\nCOPY . /app\nWORKDIR /app\nRUN pip install -r requirements.txt\nCMD [\"python\", \"app.py\"]",
            "vector": np.random.rand(384).tolist(),
            "metadata": {"language": "docker", "topic": "containerization", "difficulty": "intermediate"}
        },
        {
            "id": "batch_entry_2",
            "content": "Git workflow: git checkout -b feature-branch\ngit add .\ngit commit -m 'Add new feature'\ngit push origin feature-branch",
            "vector": np.random.rand(384).tolist(),
            "metadata": {"language": "git", "topic": "workflow", "difficulty": "beginner"}
        }
    ]

    batch_result = await tool.execute({
        "command": "add_batch",
        "entries": batch_entries
    })

    if batch_result.error_code == 0:
        print("✅ Batch entries added successfully")
    else:
        print(f"❌ Failed to add batch: {batch_result.error}")

    # Example 6: List collections
    print("\n📋 Listing available collections...")
    list_result = await tool.execute({
        "command": "list_collections"
    })

    if list_result.error_code == 0:
        print("Available collections:")
        print(list_result.output)
    else:
        print(f"Failed to list collections: {list_result.error}")

    # Example 7: Delete an entry
    print("\n🗑️  Deleting an entry...")
    delete_result = await tool.execute({
        "command": "delete_entry",
        "entry_id": "batch_entry_1"
    })

    if delete_result.error_code == 0:
        print("✅ Entry deleted successfully")
    else:
        print(f"❌ Failed to delete entry: {delete_result.error}")

    # Final count
    final_count = await tool.execute({"command": "count_entries"})
    if final_count.error_code == 0:
        print(f"\n📊 Final entry count: {final_count.output.split(': ')[1]}")

    print("\n🎉 Vector search example completed!")
    print("\n💡 Note: This example uses random vectors for demonstration.")
    print("   In production, use proper embedding models like sentence-transformers.")


if __name__ == "__main__":
    asyncio.run(vector_search_example())