#!/usr/bin/env python3
"""
Test script to verify Qwen3 Coder model integration with ModelScope.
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


async def test_qwen3_coder_model():
    """Test the Qwen3 Coder model specifically."""
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"
    config = Config.create(config_file=str(config_path))

    print("Testing Qwen3 Coder model integration...")
    print("=" * 50)

    # Find the Qwen3 Coder model
    qwen3_model = config.models.get("qwen3-coder-480b")
    if not qwen3_model:
        print("✗ Qwen3 Coder model not found in configuration")
        return False

    print(f"✓ Found Qwen3 Coder model: {qwen3_model.model}")
    print(f"✓ Provider: {qwen3_model.model_provider.provider}")
    print(f"✓ Base URL: {qwen3_model.model_provider.base_url}")
    print(f"✓ API Key configured: {'Yes' if qwen3_model.model_provider.api_key else 'No'}")

    # Create a simple agent for testing
    agent = MultiBackendAgent(
        name="qwen3-coder-test-agent",
        models=[qwen3_model],  # Only use Qwen3 Coder for this test
        selection_strategy="primary",
        temperatures=(0.3,),  # Lower temperature for coding
        max_tokens=512,
        dry_run=False  # Set to True to test without API calls
    )

    # Simple test task
    task = AgentTaskSpec(
        task_id="qwen3_coder_test",
        objective="Write a Python function to reverse a string without using built-in functions",
        context={"type": "coding"}
    )

    print("\nTesting Qwen3 Coder model with a coding task...")
    print("-" * 40)

    try:
        result = await agent.run(task)

        if result.success:
            print("✓ Task completed successfully!")
            for i, candidate in enumerate(result.candidates):
                print(f"Response {i+1}:")
                print(f"  {candidate.content[:300]}...")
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
    asyncio.run(test_qwen3_coder_model())