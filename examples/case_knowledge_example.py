#!/usr/bin/env python3
"""
FM Agent Case Knowledge Base Tool Example

This example demonstrates how to use the CaseKnowledgeTool to store,
retrieve, and search problem-solution cases for learning from past experiences.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.tools.case_tool import CaseKnowledgeTool


async def case_knowledge_example():
    """Demonstrate case knowledge base functionality."""

    print("🔍 FM Agent Case Knowledge Base Example")
    print("=" * 50)

    # Initialize the case knowledge tool
    tool = CaseKnowledgeTool(storage_path="./data/cases")

    # Example 1: Store programming problem cases
    print("\n📝 Storing programming problem cases...")

    programming_cases = [
        {
            "problem_description": "Python ImportError: No module named 'requests'",
            "solution": "Install the requests package using: pip install requests. If using virtual environment, activate it first.",
            "tags": ["python", "import", "pip", "module"]
        },
        {
            "problem_description": "JavaScript async function hangs without error",
            "solution": "Check for unhandled promise rejections. Ensure all async operations have proper error handling with try/catch blocks.",
            "tags": ["javascript", "async", "promise", "error-handling"]
        },
        {
            "problem_description": "Git merge conflict in package.json",
            "solution": "Use git status to see conflicted files. Edit the file manually to choose which changes to keep, then run git add and git commit.",
            "tags": ["git", "merge", "conflict", "json"]
        }
    ]

    stored_cases = []
    for case_data in programming_cases:
        result = await tool.execute({
            "command": "store_case",
            **case_data
        })
        if result.error_code == 0:
            case_id = result.output.split("ID: ")[1].split("\n")[0]
            stored_cases.append(case_id)
            print(f"✅ Stored case: {case_id}")
        else:
            print(f"❌ Failed to store case: {result.error}")

    # Example 2: Search for cases
    print("\n🔎 Searching for Python-related cases...")
    search_result = await tool.execute({
        "command": "search_cases",
        "query": "python",
        "tags": ["python"],
        "limit": 5
    })

    if search_result.error_code == 0:
        print("Found cases:")
        lines = search_result.output.strip().split('\n')
        for line in lines[1:]:  # Skip the header
            if line.strip():
                print(f"  {line}")
    else:
        print(f"Search failed: {search_result.error}")

    # Example 3: Get a specific case
    if stored_cases:
        print(f"\n📖 Retrieving case: {stored_cases[0]}")
        get_result = await tool.execute({
            "command": "get_case",
            "case_id": stored_cases[0]
        })

        if get_result.error_code == 0:
            print("Case details:")
            print(get_result.output)
        else:
            print(f"Failed to get case: {get_result.error}")

    # Example 4: Find similar cases
    print("\n🎯 Finding similar cases to 'import error'...")
    similar_result = await tool.execute({
        "command": "find_similar_cases",
        "problem_description": "I can't import numpy in my Python script",
        "limit": 3
    })

    if similar_result.error_code == 0:
        print("Similar cases found:")
        print(similar_result.output)
    else:
        print(f"Similar search failed: {similar_result.error}")

    # Example 5: Update a case
    if stored_cases:
        print(f"\n✏️  Updating case: {stored_cases[0]}")
        update_result = await tool.execute({
            "command": "update_case",
            "case_id": stored_cases[0],
            "updates": {
                "tags": ["python", "import", "pip", "module", "updated"],
                "solution": "Enhanced solution: First check if you're in the correct virtual environment with 'which python'. Then install with 'pip install requests'. For conda environments, use 'conda install requests' instead."
            }
        })

        if update_result.error_code == 0:
            print("✅ Case updated successfully")
        else:
            print(f"❌ Failed to update case: {update_result.error}")

    # Example 6: List all cases
    print("\n📋 Listing all cases...")
    list_result = await tool.execute({
        "command": "list_cases",
        "limit": 10
    })

    if list_result.error_code == 0:
        print("All cases:")
        print(list_result.output)
    else:
        print(f"Failed to list cases: {list_result.error}")

    print("\n🎉 Case knowledge base example completed!")


if __name__ == "__main__":
    asyncio.run(case_knowledge_example())