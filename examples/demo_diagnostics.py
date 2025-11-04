#!/usr/bin/env python3
"""
Demo script showing the improved FM Agent CLI diagnostics and error handling.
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

async def demo_diagnostics():
    """Demonstrate the improved diagnostics functionality."""

    console.print("[bold blue]🚀 FM Agent CLI Diagnostics Demo[/bold blue]\n")

    console.print("[yellow]This demo shows the improved error handling and API key diagnostics:[/yellow]")
    console.print("• API key status checking")
    console.print("• Model provider compatibility validation")
    console.print("• Automatic dry-run mode detection")
    console.print("• Clear error messages for troubleshooting\n")

    # Demo 1: Show diagnostics with current environment
    console.print("[cyan]Demo 1: Current Environment Diagnostics[/cyan]")
    cli = FMAgentCLI(
        model_provider="openai",
        model_name="gpt-4o",
        agent_type="react",
        dry_run=None  # Auto-detect
    )
    console.print()

    # Demo 2: Show what happens with debug mode
    console.print("[cyan]Demo 2: Debug Mode (--debug-litellm)[/cyan]")
    console.print("When you run with --debug-litellm, you'll see detailed litellm debug output")
    console.print("This helps diagnose API connection issues.\n")

    # Demo 3: Show dry-run mode
    console.print("[cyan]Demo 3: Dry-run Mode (--dry-run true)[/cyan]")
    console.print("Use --dry-run true to force dry-run mode for testing without API calls")
    console.print("Use --dry-run false to force live mode (will warn if no keys)")
    console.print("Use --dry-run auto (default) to automatically detect based on available keys\n")

    # Demo 4: Show usage examples
    console.print("[cyan]Demo 4: Usage Examples[/cyan]")
    console.print("```bash")
    console.print("# Basic usage with auto-detection")
    console.print("python src/fm_agent_cli.py --agent-type react --task 'create hello.py'")
    console.print("")
    console.print("# Force dry-run mode")
    console.print("python src/fm_agent_cli.py --agent-type react --dry-run true --task 'create hello.py'")
    console.print("")
    console.print("# Enable debug mode for troubleshooting")
    console.print("python src/fm_agent_cli.py --agent-type react --debug-litellm --task 'create hello.py'")
    console.print("")
    console.print("# Use DeepSeek with proper model format")
    console.print("python src/fm_agent_cli.py --model-provider deepseek --model deepseek/deepseek-chat --task 'create hello.py'")
    console.print("```")

    console.print("\n[green]✅ Demo completed! The CLI now provides much better diagnostics and error handling.[/green]")

if __name__ == "__main__":
    asyncio.run(demo_diagnostics())