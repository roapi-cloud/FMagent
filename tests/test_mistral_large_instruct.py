#!/usr/bin/env python3
"""
Test script to verify Mistral Large Instruct model integration with ModelScope.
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


async def test_mistral_large_instruct_model():
    """Test the Mistral Large Instruct model specifically."""
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"
    config = Config.create(config_file=str(config_path))

    print("Testing Mistral Large Instruct model integration...")
    print("=" * 50)

    # Find the Mistral Large Instruct model
    mistral_model = config.models.get("mistral-large-instruct")
    if not mistral_model:
        print("✗ Mistral Large Instruct model not found in configuration")
        return False

    print(f"✓ Found Mistral Large Instruct model: {mistral_model.model}")
    print(f"✓ Provider: {mistral_model.model_provider.provider}")
    print(f"✓ Base URL: {mistral_model.model_provider.base_url}")
    print(f"✓ API Key configured: {'Yes' if mistral_model.model_provider.api_key else 'No'}")

    # Create a simple agent for testing
    agent = MultiBackendAgent(
        name="mistral-large-instruct-test-agent",
        models=[mistral_model],  # Only use Mistral Large Instruct for this test
        selection_strategy="primary",
        temperatures=(0.7,),
        max_tokens=512,
        dry_run=False  # Set to True to test without API calls
    )

    # Simple test task
    task = AgentTaskSpec(
        task_id="mistral_large_instruct_test",
        objective="Explain the concept of neural networks in simple terms",
        context={"type": "educational"}
    )

    print("\nTesting Mistral Large Instruct model with an educational task...")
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
    asyncio.run(test_mistral_large_instruct_model())