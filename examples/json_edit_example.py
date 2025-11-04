#!/usr/bin/env python3
"""
FM Agent JSON Edit Tool Example

This example demonstrates how to         # E        update_result = await tool.execute({
            "operation": "set",
            "json_path": "$.users[1].email",
            "value": "bob.smith@example.com",
            "file_path": temp_file
        }) 3: Update existing value
        print("\n📝 Example 3: Update existing user email")

        update_result = await tool.execute({
            "operation": "set",
            "json_path": "$.users[1].email",
            "value": "bob.smith@example.com",
            "file_path": temp_file
        })SONEditTool to perform
structured JSON operations like append, upsert, and query.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.tools.json_edit_tool import JSONEditTool


async def json_edit_example():
    """Demonstrate JSON editing functionality."""

    print("📝 FM Agent JSON Edit Tool Example")
    print("=" * 50)

    # Initialize the JSON edit tool
    tool = JSONEditTool()

    # Create a temporary JSON file for demonstration
    sample_data = {
        "users": [
            {"id": 1, "name": "Alice", "email": "alice@example.com"},
            {"id": 2, "name": "Bob", "email": "bob@example.com"}
        ],
        "settings": {
            "theme": "dark",
            "notifications": True
        },
        "metadata": {
            "version": "1.0",
            "created": "2024-01-01"
        }
    }

    # Create temporary file in project directory to satisfy path constraints
    temp_file = str(Path(__file__).parent.parent / "temp_sample.json")
    with open(temp_file, 'w') as f:
        json.dump(sample_data, f, indent=2)

    print(f"\n📄 Created sample JSON file: {temp_file}")
    print("Original content:")
    print(json.dumps(sample_data, indent=2))

    try:
        # Example 1: Append to an array
        print("\n➕ Example 1: Append to users array")

        append_result = await tool.execute({
            "operation": "append",
            "json_path": "$.users",
            "value": {"id": 3, "name": "Charlie", "email": "charlie@example.com"},
            "file_path": temp_file
        })

        if append_result.error_code == 0:
            print("✅ Successfully appended user")
            print("Updated users array:")
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
                print(json.dumps(updated_data["users"], indent=2))
        else:
            print(f"❌ Append failed: {append_result.error}")

        # Example 2: Upsert (update existing or insert new)
        print("\n🔄 Example 2: Upsert user settings")

        upsert_result = await tool.execute({
            "operation": "upsert",
            "json_path": "$.settings.language",
            "value": "en",
            "file_path": temp_file
        })

        if upsert_result.error_code == 0:
            print("✅ Successfully upserted language setting")
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
                print("Updated settings:")
                print(json.dumps(updated_data["settings"], indent=2))
        else:
            print(f"❌ Upsert failed: {upsert_result.error}")

        # Example 3: Update existing value
        print("\n📝 Example 3: Update existing user email")

        update_result = await tool.execute({
            "operation": "set",
            "json_path": "$.users[1].email",
            "value": "bob.smith@example.com",
            "file_path": temp_file
        })

        if update_result.error_code == 0:
            print("✅ Successfully updated Bob's email")
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
                bob = next(u for u in updated_data["users"] if u["name"] == "Bob")
                print(f"Bob's new email: {bob['email']}")
        else:
            print(f"❌ Update failed: {update_result.error}")

        # Example 4: Query JSON data
        print("\n🔍 Example 4: Query users with specific criteria")

        query_result = await tool.execute({
            "operation": "view",
            "json_path": "$.users",
            "file_path": temp_file
        })

        if query_result.error_code == 0:
            print("✅ Query successful")
            print("Users array:")
            print(query_result.output)
        else:
            print(f"❌ Query failed: {query_result.error}")

        # Example 5: Complex upsert with nested objects
        print("\n🏗️  Example 5: Add nested configuration")

        nested_result = await tool.execute({
            "operation": "upsert",
            "json_path": "$.settings.advanced",
            "value": {
                "cache": True,
                "timeout": 30,
                "retries": 3
            },
            "file_path": temp_file
        })

        if nested_result.error_code == 0:
            print("✅ Successfully added advanced settings")
            with open(temp_file, 'r') as f:
                updated_data = json.load(f)
                print("Advanced settings:")
                print(json.dumps(updated_data["settings"]["advanced"], indent=2))
        else:
            print(f"❌ Nested upsert failed: {nested_result.error}")

        # Example 6: Show final JSON structure
        print("\n📋 Example 6: Final JSON structure")

        with open(temp_file, 'r') as f:
            final_data = json.load(f)

        print("Final JSON content:")
        print(json.dumps(final_data, indent=2))

        # Example 7: Error handling demonstration
        print("\n⚠️  Example 7: Error handling - invalid JSONPath")

        error_result = await tool.execute({
            "operation": "view",
            "json_path": "$.invalid.path[",
            "file_path": temp_file
        })

        if error_result.error_code != 0:
            print("✅ Error handling works correctly")
            print(f"Error message: {error_result.error}")
        else:
            print("❌ Expected error but got success")

    finally:
        # Clean up temporary file
        if Path(temp_file).exists():
            Path(temp_file).unlink()
        print(f"\n🧹 Cleaned up temporary file: {temp_file}")

    # Example 8: Usage patterns and best practices
    print("\n💡 JSON Edit Tool Best Practices:")

    best_practices = [
        "Use append for adding to arrays, upsert for key-value updates",
        "JSONPath expressions allow precise targeting of nested data",
        "Always validate JSONPath syntax before using in production",
        "Use query operation to preview changes before applying them",
        "Backup important JSON files before bulk operations",
        "Test operations on sample data first"
    ]

    for i, practice in enumerate(best_practices, 1):
        print(f"   {i}. {practice}")

    # Example 9: Integration scenarios
    print("\n🔗 Integration with Other Tools:")

    integrations = [
        "Use with case_knowledge_base to store JSON transformation patterns",
        "Combine with vector_search to find similar JSON structures",
        "Use shell_security to safely backup JSON files before editing",
        "Store JSON edit operations in case_knowledge_base for reuse"
    ]

    for i, integration in enumerate(integrations, 1):
        print(f"   {i}. {integration}")

    print("\n🎉 JSON Edit example completed!")
    print("\n📚 Supported Operations:")
    print("   • append: Add to arrays")
    print("   • upsert: Update or insert values")
    print("   • query: Read JSON data with JSONPath")


if __name__ == "__main__":
    asyncio.run(json_edit_example())