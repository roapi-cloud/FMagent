#!/usr/bin/env python3
"""
Simple test script to validate multi-backend configuration loading.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    from fm_agent.utils.config import Config
    print("✓ Successfully imported Config")
except ImportError as e:
    print(f"✗ Failed to import Config: {e}")
    sys.exit(1)

def test_config_loading():
    """Test loading the multi-backend configuration."""
    config_path = Path(__file__).parent.parent / "conf" / "multi_backend_config.yaml"

    if not config_path.exists():
        print(f"✗ Configuration file not found: {config_path}")
        return False

    try:
        config = Config.create(config_file=str(config_path))
        print("✓ Successfully loaded configuration")

        # Validate structure
        if not hasattr(config, 'models') or not config.models:
            print("✗ No models found in configuration")
            return False
        print(f"✓ Found {len(config.models)} models")

        if not hasattr(config, 'model_providers') or not config.model_providers:
            print("✗ No model providers found in configuration")
            return False
        print(f"✓ Found {len(config.model_providers)} model providers")

        if not hasattr(config, 'trae_agent'):
            print("✗ No trae_agent configuration found")
            return False
        print("✓ Found trae_agent configuration")

        # Validate agent has multiple models
        agent = config.trae_agent
        if not hasattr(agent, 'models') or len(agent.models) <= 1:
            print("✗ Agent should have multiple models configured")
            return False
        print(f"✓ Agent configured with {len(agent.models)} models")

        # Validate selection strategy
        if not hasattr(agent, 'model_selection_strategy'):
            print("✗ No model selection strategy configured")
            return False
        print(f"✓ Selection strategy: {agent.model_selection_strategy}")

        return True

    except Exception as e:
        print(f"✗ Failed to load configuration: {e}")
        return False

def test_agent_import():
    """Test importing the MultiBackendAgent."""
    try:
        from fm_agent.llm_agent import MultiBackendAgent
        print("✓ Successfully imported MultiBackendAgent")

        # Check if class has required methods
        required_methods = ['__init__', 'run', '_select_model', 'shutdown']
        for method in required_methods:
            if not hasattr(MultiBackendAgent, method):
                print(f"✗ MultiBackendAgent missing method: {method}")
                return False
        print("✓ MultiBackendAgent has all required methods")

        return True

    except ImportError as e:
        print(f"✗ Failed to import MultiBackendAgent: {e}")
        return False

if __name__ == "__main__":
    print("Testing Multi-Backend Configuration Setup")
    print("=" * 50)

    success = True
    success &= test_config_loading()
    success &= test_agent_import()

    print("=" * 50)
    if success:
        print("✓ All tests passed! Multi-backend setup is ready.")
        print("\nNext steps:")
        print("1. Set your API keys as environment variables")
        print("2. Run: python multi_backend_example.py")
    else:
        print("✗ Some tests failed. Please check the configuration.")

    sys.exit(0 if success else 1)