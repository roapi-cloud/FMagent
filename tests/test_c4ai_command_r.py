#!/usr/bin/env python3
"""
Test script to verify C4AI Command-R Plus model integration with ModelScope.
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


async def test_c4ai_command_r_model():
    """Test the C4AI Command-R Plus model specifically."""
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"
    config = Config.create(config_file=str(config_path))

    print("Testing C4AI Command-R Plus model integration...")
    print("=" * 50)

    # Find the C4AI Command-R Plus model
    c4ai_model = config.models.get("c4ai-command-r-plus")
    if not c4ai_model:
        print("✗ C4AI Command-R Plus model not found in configuration")
        return False

    print(f"✓ Found C4AI Command-R Plus model: {c4ai_model.model}")
    print(f"✓ Provider: {c4ai_model.model_provider.provider}")
    print(f"✓ Base URL: {c4ai_model.model_provider.base_url}")
    print(f"✓ API Key configured: {'Yes' if c4ai_model.model_provider.api_key else 'No'}")

    # Create a simple agent for testing
    agent = MultiBackendAgent(
        name="c4ai-command-r-test-agent",
        models=[c4ai_model],  # Only use C4AI Command-R Plus for this test
        selection_strategy="primary",
        temperatures=(0.7,),
        max_tokens=512,
        dry_run=False  # Set to True to test without API calls
    )

    # Simple test task
    task = AgentTaskSpec(
        task_id="c4ai_command_r_test",
        objective="Explain the difference between machine learning and deep learning",
        context={"type": "educational"}
    )

    print("\nTesting C4AI Command-R Plus model with an educational task...")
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
    asyncio.run(test_c4ai_command_r_model())