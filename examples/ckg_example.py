#!/usr/bin/env python3
"""
FM Agent CKG (Code Knowledge Graph) Tool Example

This example demonstrates how to use the CKGTool to analyze and query
the code knowledge graph of a codebase.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.tools.ckg_tool import CKGTool


async def ckg_example():
    """Demonstrate CKG functionality."""

    print("🕸️  FM Agent Code Knowledge Graph (CKG) Example")
    print("=" * 50)

    # Initialize the CKG tool
    tool = CKGTool()

    # Note: CKG requires a codebase to analyze. For this example,
    # we'll demonstrate the tool interface. In practice, you'd run this
    # on an actual codebase.

    print("\n📝 CKG Tool Commands Available:")
    print("   • search_function - Search for functions in the codebase")
    print("   • search_class - Search for classes in the codebase")
    print("   • search_class_method - Search for class methods")

    # Example 1: Try to search for functions (will likely return empty on this repo structure)
    print("\n🔍 Searching for functions containing 'tool'...")

    try:
        result = await tool.execute({
            "command": "search_function",
            "query": "tool",
            "codebase_path": str(Path(__file__).parent.parent),  # Point to the fm-agent repo
            "print_body": False  # Don't print full function bodies
        })

        if result.error_code == 0:
            print("Functions found:")
            print(result.output)
        else:
            print(f"No functions found or error: {result.error}")
    except Exception as e:
        print(f"CKG search failed (expected in demo): {e}")

    # Example 2: Try to search for classes
    print("\n🏗️  Searching for classes containing 'Tool'...")

    try:
        result = await tool.execute({
            "command": "search_class",
            "query": "Tool",
            "codebase_path": str(Path(__file__).parent.parent),
            "print_body": False
        })

        if result.error_code == 0:
            print("Classes found:")
            print(result.output)
        else:
            print(f"No classes found or error: {result.error}")
    except Exception as e:
        print(f"CKG search failed (expected in demo): {e}")

    # Example 3: Demonstrate CKG tool interface
    print("\n📋 CKG Tool Interface Demonstration:")

    # Show what the tool expects
    print("\nTool Parameters:")
    print("- command: The CKG operation to perform")
    print("- query: Search term for functions/classes")
    print("- codebase_path: Path to the codebase to analyze")
    print("- print_body: Whether to include full code bodies (default: True)")

    # Example 4: Show expected usage patterns
    print("\n💡 Expected Usage Patterns:")

    usage_examples = [
        {
            "description": "Find all functions related to 'security'",
            "command": {
                "command": "search_function",
                "query": "security",
                "codebase_path": "/path/to/your/project",
                "print_body": False
            }
        },
        {
            "description": "Find classes containing 'Manager'",
            "command": {
                "command": "search_class",
                "query": "Manager",
                "codebase_path": "/path/to/your/project",
                "print_body": True
            }
        },
        {
            "description": "Find methods in classes containing 'Service'",
            "command": {
                "command": "search_class_method",
                "query": "Service",
                "codebase_path": "/path/to/your/project",
                "print_body": False
            }
        }
    ]

    for i, example in enumerate(usage_examples, 1):
        print(f"\n{i}. {example['description']}")
        print(f"   Command: {example['command']}")

    # Example 5: Show CKG benefits
    print("\n🎯 CKG Benefits:")
    print("   • Fast code search across large codebases")
    print("   • Understand code structure and relationships")
    print("   • Find similar functions or classes")
    print("   • Navigate complex codebases efficiently")
    print("   • Support refactoring and code analysis")

    # Example 6: Integration with other tools
    print("\n🔗 Integration with Other FM Agent Tools:")

    integration_scenarios = [
        "Use CKG to find relevant code before using case_knowledge_base to find similar problems",
        "Combine CKG search results with vector_search for semantic code understanding",
        "Use shell_security to safely execute commands found through CKG analysis",
        "Store CKG-discovered patterns in case_knowledge_base for future reference"
    ]

    for i, scenario in enumerate(integration_scenarios, 1):
        print(f"   {i}. {scenario}")

    print("\n🎉 CKG example completed!")
    print("\n💡 Note: For full CKG functionality, run this on a larger codebase.")
    print("   The CKG builds incrementally and persists its analysis for fast subsequent queries.")


if __name__ == "__main__":
    asyncio.run(ckg_example())