#!/usr/bin/env python3
"""Test script for LLM retry functionality with real API tokens."""

import asyncio
import os
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from fm_agent import ReActAgent, AgentTaskSpec

async def test_retry_functionality():
    """Test the retry functionality with real API tokens."""

    # Check if API key is set
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        print("❌ DEEPSEEK_API_KEY environment variable not set!")
        print("Please set it with: export DEEPSEEK_API_KEY='your-api-key-here'")
        return

    print(f"✅ Found API key (length: {len(api_key)})")
    print("🔄 Testing ReActAgent with retry functionality...")

    # Create ReActAgent
    agent = ReActAgent(
        name="test-agent",
        model="deepseek/deepseek-chat",
        temperatures=(0.2,),
        max_tokens=1024,
        dry_run=False,
        max_steps=3  # Limit steps for testing
    )

    # Create a simple task
    task = AgentTaskSpec(
        task_id="test_retry",
        objective="Create a simple hello world Python script and save it as test_hello.py",
        context={
            "working_directory": str(Path.cwd()),
            "repo_root": str(Path.cwd()),
        },
        max_steps=5
    )

    try:
        print("🤖 Running task...")
        result = await agent.run(task)

        if result.success:
            print("✅ Task completed successfully!")
            print(f"📊 Stats: {result.stats}")
            if result.candidates:
                print(f"📝 Response: {result.candidates[0].content[:200]}...")
        else:
            print(f"❌ Task failed: {result.error}")
            print(f"📊 Stats: {result.stats}")

    except Exception as e:
        print(f"💥 Exception occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_retry_functionality())