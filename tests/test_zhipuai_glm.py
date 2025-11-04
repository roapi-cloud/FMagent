#!/usr/bin/env python3
"""
Test script to verify ZhipuAI GLM-4.5 model integration with ModelScope.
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


async def test_zhipuai_glm_model():
    """Test the ZhipuAI GLM-4.5 model specifically."""
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"
    config = Config.create(config_file=str(config_path))

    print("Testing ZhipuAI GLM-4.5 model integration...")
    print("=" * 50)

    # Find the ZhipuAI GLM-4.5 model
    zhipuai_model = config.models.get("zhipuai-glm-4-5")
    if not zhipuai_model:
        print("✗ ZhipuAI GLM-4.5 model not found in configuration")
        return False

    print(f"✓ Found ZhipuAI GLM-4.5 model: {zhipuai_model.model}")
    print(f"✓ Provider: {zhipuai_model.model_provider.provider}")
    print(f"✓ Base URL: {zhipuai_model.model_provider.base_url}")
    print(f"✓ API Key configured: {'Yes' if zhipuai_model.model_provider.api_key else 'No'}")

    # Create a simple agent for testing
    agent = MultiBackendAgent(
        name="zhipuai-test-agent",
        models=[zhipuai_model],  # Only use ZhipuAI GLM-4.5 for this test
        selection_strategy="primary",
        temperatures=(0.7,),
        max_tokens=512,
        dry_run=False  # Set to True to test without API calls
    )

    # Simple test task
    task = AgentTaskSpec(
        task_id="zhipuai_test",
        objective="Explain the concept of machine learning in simple terms",
        context={"type": "educational"}
    )

    print("\nTesting ZhipuAI GLM-4.5 model with an educational task...")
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
    asyncio.run(test_zhipuai_glm_model())