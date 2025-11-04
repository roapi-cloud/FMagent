#!/usr/bin/env python3
"""
Example script showing how to use multiple LLM backends with FM Agent.

This script demonstrates:
1. Loading configuration with multiple model providers
2. Creating a MultiBackendAgent that can switch between models
3. Running tasks with different model selection strategies
"""

import asyncio
import os
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.models import AgentTaskSpec
from fm_agent.llm_agent import MultiBackendAgent
from fm_agent.utils.config import Config


async def main():
    # Load configuration
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"
    config = Config.create(config_file=str(config_path))

    print("Available models:")
    for name, model in config.models.items():
        provider = model.model_provider
        print(f"  - {name}: {model.model} via {provider.provider} ({provider.base_url or 'official API'})")

    print(f"\nAgent configuration:")
    print(f"  Primary model: {config.trae_agent.model.model}")
    print(f"  Available models: {[m.model for m in config.trae_agent.models]}")
    print(f"  Selection strategy: {config.trae_agent.model_selection_strategy}")

    # Create MultiBackendAgent
    agent = MultiBackendAgent(
        name="multi-backend-agent",
        models=config.trae_agent.models,
        selection_strategy=config.trae_agent.model_selection_strategy,
        temperatures=(0.2, 0.7),  # Generate multiple variants
        max_tokens=1024,
        dry_run=False  # Set to True for testing without API calls
    )

    # Example tasks to demonstrate different model selection
    tasks = [
        AgentTaskSpec(
            task_id="coding_task",
            objective="Write a Python function to calculate fibonacci numbers with memoization",
            context={"type": "coding"}
        ),
        AgentTaskSpec(
            task_id="analysis_task",
            objective="Analyze the performance implications of different caching strategies",
            context={"type": "analysis"}
        ),
        AgentTaskSpec(
            task_id="general_task",
            objective="Explain how machine learning models are trained",
            context={"type": "educational"}
        )
    ]

    print("\n" + "="*60)
    print("Running tasks with MultiBackendAgent...")
    print("="*60)

    for task in tasks:
        print(f"\nTask: {task.objective}")
        print("-" * 40)

        try:
            result = await agent.run(task)

            if result.success:
                for i, candidate in enumerate(result.candidates):
                    model_used = candidate.metadata.get("selected_model", "unknown")
                    provider_used = candidate.metadata.get("model_provider", "unknown")
                    print(f"Variant {i+1} (Model: {model_used}, Provider: {provider_used}):")
                    print(f"  {candidate.content[:200]}...")
                    print()
            else:
                print(f"Task failed: {result.error}")

        except Exception as e:
            print(f"Error running task: {e}")

    await agent.shutdown()


if __name__ == "__main__":
    # Set API keys from environment variables
    # You can set these in your .env file or environment
    required_env_vars = [
        "OPENAI_API_KEY",
        "DEEPSEEK_API_KEY",
        # Add other API keys as needed
    ]

    missing_vars = [var for var in required_env_vars if not os.getenv(var)]
    if missing_vars:
        print(f"Warning: Missing environment variables: {missing_vars}")
        print("Set them in your environment or .env file")
        print("Running in dry-run mode...")

        # Modify the script to run in dry-run mode
        import sys
        sys.argv.append("--dry-run")

    asyncio.run(main())