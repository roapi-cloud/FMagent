#!/usr/bin/env python3
"""
Simple test to verify CLI dia        # Test 4: Force live mode with no keys - should warn
    success4 = run_test(
        "Force live mode with no keys (should warn)",
        {},  # No env vars
        ["--agent-type", "react", "--model-provider", "openai", "--model", "gpt-4o", "--dry-run", "false", "--task", "echo hello"]
    )cs work correctly.
"""

import subprocess
import sys
from pathlib import Path

def run_test(description, env_vars, cli_args):
    """Run a test with specific environment and CLI args."""
    print(f"\n🧪 {description}")

    # Prepare environment
    env = {}
    for key in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY"]:
        if key in env_vars:
            env[key] = env_vars[key]

    # Run the test
    cmd = [sys.executable, "src/fm_agent_cli.py"] + cli_args
    result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=Path(__file__).parent)

    # Print output
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(f"STDERR: {result.stderr}")

    return result.returncode == 0

def main():
    """Run diagnostic tests."""
    print("🧪 Testing FM Agent CLI Diagnostics")

    # Test 1: No API keys - should show dry-run warning
    success1 = run_test(
        "No API keys (should show dry-run mode)",
        {},  # No env vars
        ["--agent-type", "react", "--model-provider", "openai", "--model", "gpt-4o", "--task", "echo hello"]
    )

    # Test 2: DeepSeek with no key - should warn about compatibility
    success2 = run_test(
        "DeepSeek provider with no matching key (should warn)",
        {},  # No env vars
        ["--agent-type", "react", "--model-provider", "deepseek", "--model", "deepseek/deepseek-chat", "--task", "echo hello"]
    )

    # Test 3: Fake API key - should work
    success3 = run_test(
        "Fake DeepSeek key (should work)",
        {"DEEPSEEK_API_KEY": "sk-fake-key-for-testing"},
        ["--agent-type", "react", "--model-provider", "deepseek", "--model", "deepseek/deepseek-chat", "--task", "echo hello"]
    )

    # Test 4: Force live mode with no keys - should warn
    success4 = run_test(
        "Force live mode with no keys (should warn)",
        {},  # No env vars
        ["--agent-type", "react", "--model-provider", "openai", "--model", "gpt-4o", "--dry-run", "false", "--task", "echo hello"]
    )

    print(f"\n✅ Tests completed: {sum([success1, success2, success3, success4])}/4 passed")

if __name__ == "__main__":
    main()