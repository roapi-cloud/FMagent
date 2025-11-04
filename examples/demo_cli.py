#!/usr/bin/env python3
"""FM Agent CLI Demo Script - Demonstrates CLI functionality without API keys."""

import subprocess
import sys
import time
from pathlib import Path

def run_command(cmd, description=""):
    """Run a command and display output."""
    print(f"\n{'='*60}")
    print(f"🔧 {description}")
    print(f"💻 Command: {cmd}")
    print('='*60)

    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=Path(__file__).parent)
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(f"⚠️  stderr: {result.stderr}")
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Run the CLI demo."""
    print("🚀 FM Agent CLI Demo")
    print("This demo shows the CLI working in dry-run mode without API keys.")

    # Test 1: Single task mode
    success1 = run_command(
        "python fm_agent_cli.py --dry-run --task \"Create a simple hello world function\"",
        "Testing single task mode with dry-run"
    )

    time.sleep(1)

    # Test 2: Interactive mode (brief)
    print(f"\n{'='*60}")
    print("🔧 Testing interactive mode (brief demo)")
    print("💻 Command: echo -e 'help\\nexit' | python fm_agent_cli.py --dry-run")
    print('='*60)

    try:
        result = subprocess.run(
            "echo -e 'help\\nexit' | python fm_agent_cli.py --dry-run",
            shell=True, capture_output=True, text=True, cwd=Path(__file__).parent
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(f"⚠️  stderr: {result.stderr}")
        success2 = result.returncode == 0
    except Exception as e:
        print(f"❌ Error: {e}")
        success2 = False

    # Test 3: Different agent types
    success3 = run_command(
        "python fm_agent_cli.py --dry-run --agent-type multi_agent --task \"Add error handling to a function\"",
        "Testing multi-agent mode with dry-run"
    )

    # Summary
    print(f"\n{'='*60}")
    print("📊 Demo Results:")
    print(f"✅ Single task mode: {'PASS' if success1 else 'FAIL'}")
    print(f"✅ Interactive mode: {'PASS' if success2 else 'FAIL'}")
    print(f"✅ Multi-agent mode: {'PASS' if success3 else 'FAIL'}")

    all_passed = success1 and success2 and success3
    print(f"\n🎉 Overall: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")

    if all_passed:
        print("\n💡 The CLI is working correctly in dry-run mode!")
        print("💡 To use with real AI models, set your API keys:")
        print("   - OPENAI_API_KEY for OpenAI models")
        print("   - ANTHROPIC_API_KEY for Claude models")
        print("   - GOOGLE_API_KEY for Gemini models")
        print("   - DEEPSEEK_API_KEY for Deepseek models")
        print("\n🚀 Then run: python fm_agent_cli.py")

if __name__ == "__main__":
    main()