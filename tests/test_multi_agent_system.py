#!/usr/bin/env python3
"""
Test script for the new multi-agent system with SWE-Bench prompts.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from fm_agent import SWEBenchAgent, AgentTaskSpec


async def test_swe_bench_agent():
    """Test the SWE-Bench optimized agent."""
    print("Testing SWE-Bench Agent...")
    print("=" * 50)

    # Create SWE-Bench agent
    agent = SWEBenchAgent(
        name="swe-agent",
        model="gpt-4o",  # Use GPT-4 for testing
        temperatures=(0.1,),
        max_tokens=4096,
        dry_run=True  # Set to True for testing without API calls
    )

    # Sample SWE-Bench style task
    task = AgentTaskSpec(
        task_id="test-issue-123",
        objective="""Fix the bug in the calculator function where division by zero is not handled properly.

The issue is that when dividing by zero, the function should raise a ValueError instead of returning infinity.

Expected behavior: raise ValueError("Cannot divide by zero")
Current behavior: returns float('inf')""",
        context={
            "repo_name": "test-repo",
            "issue_number": 123,
            "issue_url": "https://github.com/test/repo/issues/123",
            "repo_root": "./",
            "test_files": ["test_calculator.py"],
            "relevant_files": ["calculator.py"]
        }
    )

    print("Running SWE-Bench agent on sample issue...")
    print("-" * 40)

    try:
        result = await agent.run(task)

        if result.success:
            print("✅ Agent completed successfully!")
            for i, candidate in enumerate(result.candidates):
                print(f"\nCandidate {i+1}:")
                print(f"Content length: {len(candidate.content)} characters")
                print(f"Metadata keys: {list(candidate.metadata.keys())}")

                # Show first 500 characters of response
                content_preview = candidate.content[:500] + "..." if len(candidate.content) > 500 else candidate.content
                print(f"Content preview:\n{content_preview}")

                # Show conversation history if available
                if "conversation_history" in candidate.metadata:
                    history = candidate.metadata["conversation_history"]
                    print(f"Conversation turns: {len(history)}")
                    for j, turn in enumerate(history):
                        print(f"  Turn {j+1}: {turn['agent']} ({len(turn['response'])} chars)")

        else:
            print(f"❌ Agent failed: {result.error}")

        print(f"\nStats: {result.stats}")

    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()

    await agent.shutdown()


async def test_multi_agent_manager():
    """Test the basic multi-agent manager."""
    print("\n\nTesting Multi-Agent Manager...")
    print("=" * 50)

    # Create multi-agent manager
    agent = SWEBenchAgent(
        name="mam-agent",
        model="gpt-4o",
        agent_type="mam",  # Use MAM architecture
        temperatures=(0.1,),
        max_tokens=4096,
        dry_run=True  # Use dry-run for testing
    )

    task = AgentTaskSpec(
        task_id="mam-test",
        objective="Simple test task for MAM architecture",
        context={"type": "test"}
    )

    print("Running MAM agent...")
    print("-" * 30)

    try:
        result = await agent.run(task)

        if result.success:
            print("✅ MAM agent completed successfully!")
            print(f"Candidates: {len(result.candidates)}")
        else:
            print(f"❌ MAM agent failed: {result.error}")

    except Exception as e:
        print(f"❌ MAM test failed: {e}")

    await agent.shutdown()


async def main():
    """Main test function."""
    print("🚀 Testing FM-Agent Multi-Agent System")
    print("=" * 60)

    await test_swe_bench_agent()
    await test_multi_agent_manager()

    print("\n" + "=" * 60)
    print("✨ Multi-Agent System Testing Complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())