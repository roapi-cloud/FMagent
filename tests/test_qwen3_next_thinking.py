#!/usr/bin/env python3
"""
Test script to verify Qwen3 Next Thinking model integration with ModelScope.
Note: This model has special reasoning content handling.
"""

import asyncio
import sys
import dotenv
dotenv.load_dotenv()
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent import AgentTaskSpec
from fm_agent.llm_agent import MultiBackendAgent
from fm_agent.utils.config import Config


async def test_qwen3_next_thinking_model():
    """Test the Qwen3 Next Thinking model specifically."""
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"
    config = Config.create(config_file=str(config_path))

    print("Testing Qwen3 Next Thinking model integration...")
    print("=" * 50)

    # Find the Qwen3 Next Thinking model
    qwen3_next_model = config.models.get("qwen3-next-thinking")
    if not qwen3_next_model:
        print("✗ Qwen3 Next Thinking model not found in configuration")
        return False

    print(f"✓ Found Qwen3 Next Thinking model: {qwen3_next_model.model}")
    print(f"✓ Provider: {qwen3_next_model.model_provider.provider}")
    print(f"✓ Base URL: {qwen3_next_model.model_provider.base_url}")
    print(f"✓ API Key configured: {'Yes' if qwen3_next_model.model_provider.api_key else 'No'}")

    # Create a simple agent for testing
    agent = MultiBackendAgent(
        name="qwen3-next-thinking-test-agent",
        models=[qwen3_next_model],  # Only use Qwen3 Next Thinking for this test
        selection_strategy="primary",
        temperatures=(0.7,),
        max_tokens=512,
        dry_run=False  # Set to True to test without API calls
    )

    # Simple test task that might benefit from reasoning
    task = AgentTaskSpec(
        task_id="qwen3_next_thinking_test",
        objective="Solve this logic puzzle: A lily pad doubles in size every day. It covers the entire pond in 30 days. On which day did it cover half the pond?",
        context={"type": "reasoning"}
    )

    print("\nTesting Qwen3 Next Thinking model with a reasoning task...")
    print("-" * 40)

    try:
        result = await agent.run(task)

        if result.success:
            print("✓ Task completed successfully!")
            for i, candidate in enumerate(result.candidates):
                print(f"Response {i+1}:")
                print(f"  {candidate.content[:400]}...")
                print()
        else:
            print(f"✗ Task failed: {result.error}")

    except Exception as e:
        print(f"✗ Error running task: {e}")
        print("This might be due to API key issues or network problems.")
        print("Make sure your ModelScope API key is valid and you have internet access.")

    await agent.shutdown()
    return True


if __name__ == "__main__":
    asyncio.run(test_qwen3_next_thinking_model())