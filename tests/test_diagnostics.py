#!/usr/bin/env python3
"""
Test script for FM Agent CLI diagnostics and error handling.
"""

import os
import sys
import asyncio
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from fm_agent_cli import FMAgentCLI
from rich.console import Console

console = Console()

async def test_diagnostics():
    """Test the diagnostic functionality of FMAgentCLI."""

    console.print("[bold blue]🧪 Testing FM Agent CLI Diagnostics[/bold blue]\n")

    # Save original environment
    original_env = {}
    for key in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY"]:
        original_env[key] = os.environ.get(key)
        if key in os.environ:
            del os.environ[key]

    try:
        # Test 1: No API keys (should use dry-run)
        console.print("[yellow]Test 1: No API keys (should auto-detect dry-run)[/yellow]")
        cli1 = FMAgentCLI(
            model_provider="openai",
            model_name="gpt-4o",
            agent_type="react",
            dry_run=None  # Auto-detect
        )
        console.print()

        # Test 2: Invalid model provider with no matching key
        console.print("[yellow]Test 2: DeepSeek provider with no key (should warn)[/yellow]")
        cli2 = FMAgentCLI(
            model_provider="deepseek",
            model_name="deepseek-chat",
            agent_type="react",
            dry_run=None  # Auto-detect
        )
        console.print()

        # Test 3: Set a fake API key to test compatibility
        console.print("[yellow]Test 3: Fake DeepSeek key (should work)[/yellow]")
        os.environ["DEEPSEEK_API_KEY"] = "sk-fake-key-for-testing-purposes"
        cli3 = FMAgentCLI(
            model_provider="deepseek",
            model_name="deepseek-chat",
            agent_type="react",
            dry_run=None  # Auto-detect
        )
        console.print()

        # Test 4: Force live mode with no keys (should warn)
        console.print("[yellow]Test 4: Force live mode with no keys (should warn)[/yellow]")
        # Remove the fake key
        if "DEEPSEEK_API_KEY" in os.environ:
            del os.environ["DEEPSEEK_API_KEY"]
        cli4 = FMAgentCLI(
            model_provider="openai",
            model_name="gpt-4o",
            agent_type="react",
            dry_run=False  # Force live mode
        )
        console.print()

    finally:
        # Restore original environment
        for key, value in original_env.items():
            if value is not None:
                os.environ[key] = value
            elif key in os.environ:
                del os.environ[key]

    console.print("[green]✅ All diagnostic tests completed![/green]")

if __name__ == "__main__":
    asyncio.run(test_diagnostics())