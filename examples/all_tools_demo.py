#!/usr/bin/env python3
"""
FM Agent All Tools Demo

This example demonstrates all 20 registered tools in FM Agent.
Run this to see the complete tool ecosystem in action.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.tools import tools_registry


async def demo_all_tools():
    """Demonstrate all available FM Agent tools."""

    print("🚀 FM Agent Complete Tool Ecosystem Demo")
    print("=" * 60)
    print(f"📊 Total tools available: {len(tools_registry)}")
    print()

    # Group tools by category for organized demo
    categories = {
        "Core Tools": [
            "bash", "str_replace_based_edit_tool", "json_edit_tool",
            "ckg", "case_knowledge_base", "vector_search", "shell_security"
        ],
        "File System Tools": [
            "view_directory", "view_file", "search_files",
            "git_diff", "python_structure", "run_shell_cmd"
        ],
        "Editor Tools": ["oh_editor"],
        "Knowledge Tools": [
            "build_knowledge", "search_knowledge",
            "dev_knowledge_fetch", "dev_knowledge_list"
        ],
        "Workflow Tools": ["sequentialthinking", "task_done"]
    }

    for category, tool_names in categories.items():
        print(f"📁 {category}:")
        print("-" * 40)

        for tool_name in tool_names:
            if tool_name in tools_registry:
                try:
                    # Instantiate tool
                    tool_class = tools_registry[tool_name]
                    tool = tool_class()

                    # Show tool info
                    print(f"✅ {tool_name}")
                    print(f"   Class: {tool_class.__name__}")
                    print(f"   Description: {tool.description[:80]}{'...' if len(tool.description) > 80 else ''}")
                    print(f"   Parameters: {len(tool.parameters)} defined")

                    # Try a simple test for some tools
                    if tool_name == "view_directory":
                        result = await tool.execute({"path": "."})
                        print(f"   🧪 Test: Listed {len(result.output.split())} items")
                    elif tool_name == "run_shell_cmd":
                        result = await tool.execute({"command": "echo 'Hello from FM Agent!'", "timeout": 5})
                        if result.output and "Hello from FM Agent!" in result.output:
                            print("   🧪 Test: Command executed successfully")
                        else:
                            print("   🧪 Test: Command execution returned unexpected result")

                except Exception as e:
                    print(f"❌ {tool_name}: Error - {e}")
            else:
                print(f"❌ {tool_name}: Not found in registry")

            print()

    print("🎉 Demo completed!")
    print("\n💡 Usage Tips:")
    print("   • All tools are now available in the main FM Agent registry")
    print("   • Tools can be accessed via tools_registry[name]")
    print("   • Each tool has proper parameter validation and error handling")
    print("   • Tools support async execution for better performance")
    print("\n🔧 Next Steps:")
    print("   • Create specific examples for tools you want to use")
    print("   • Integrate tools into your FM Agent workflows")
    print("   • Explore tool combinations for complex tasks")


if __name__ == "__main__":
    asyncio.run(demo_all_tools())