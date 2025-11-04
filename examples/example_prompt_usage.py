#!/usr/bin/env python3
"""
Example script demonstrating how to use all available prompts in FM-Agent.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from fm_agent.prompt import (
    ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
    SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11,
    ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
    ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
    ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
    ISSUE_RESOLVE_MAM_SYSTEM_PROMPT,
    RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT,
    TRAE_AGENT_SYSTEM_PROMPT,
    DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT,
    DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT,
    DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT,
    DEV_KNOWLEDGE_SUMMARY_USER_PROMPT,
    GUIDING_QUESTIONS_PROMPT,
)


def demonstrate_prompt_usage():
    """Demonstrate how to use different types of prompts."""

    print("🎭 FM-Agent Prompt Usage Examples")
    print("=" * 60)

    # Example 1: Multi-Agent Supervisor Prompt
    print("\n1. Multi-Agent Supervisor Prompt")
    print("-" * 40)
    print("This prompt coordinates multiple specialized agents for complex problem solving.")
    print(f"Length: {len(ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT)} characters")
    print("Preview:", ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT[:100] + "...")

    # Example 2: SWE-Bench Problem Decoder
    print("\n2. SWE-Bench Problem Decoder Prompt")
    print("-" * 40)
    print("Advanced problem analysis optimized for GitHub issues.")
    print(f"Length: {len(SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11)} characters")
    print("Preview:", SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11[:100] + "...")

    # Example 3: Template-based Context Manager
    print("\n3. Context Manager Template Prompt")
    print("-" * 40)
    print("Template for explaining file relevance in search results.")
    print(f"Template length: {len(RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT.template)} characters")

    # Example usage of the template
    filled_template = RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT.substitute(
        search_term="calculator",
        k="3",
        full_result='[{"file": "calc.py", "code": "def add(a,b): return a+b"}]'
    )
    print("Example filled template:", filled_template[:150] + "...")

    # Example 4: Developer Knowledge Analysis
    print("\n4. Developer Knowledge Analysis Prompts")
    print("-" * 40)
    print("System prompt for issue analysis:")
    print(f"Length: {len(DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT)} characters")
    print("User prompt for detailed analysis:")
    print(f"Length: {len(DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT)} characters")

    # Example 5: Trae Agent Prompt
    print("\n5. Trae Agent Prompt")
    print("-" * 40)
    print("Expert AI software engineering agent for comprehensive problem solving.")
    print(f"Length: {len(TRAE_AGENT_SYSTEM_PROMPT)} characters")
    print("Key features: reproduction, debugging, testing, verification")

    # Example 6: Guiding Questions
    print("\n6. Guiding Questions Template")
    print("-" * 40)
    print("Template for extracting phase-specific guiding questions.")
    print(f"Length: {len(GUIDING_QUESTIONS_PROMPT)} characters")

    print("\n" + "=" * 60)
    print("✨ All prompts are ready for use in your agents!")
    print("\nTo use these prompts in your agents:")
    print("1. Import the desired prompts from fm_agent.prompt")
    print("2. Use them as system messages or user prompts in your LLM calls")
    print("3. For templates, use .substitute() to fill in variables")


def create_prompt_summary():
    """Create a summary of all available prompts."""

    prompts_info = [
        ("Multi-Agent Prompts", [
            ("ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT", "Coordinates multi-agent workflow"),
            ("SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11", "Advanced problem analysis for SWE-Bench"),
            ("ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT", "Solution planning"),
            ("ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT", "Code implementation"),
            ("ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT", "Solution validation"),
            ("ISSUE_RESOLVE_MAM_SYSTEM_PROMPT", "Unified multi-agent approach"),
        ]),
        ("Context Management", [
            ("RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT", "Explains file relevance (Template)"),
        ]),
        ("Agent Prompts", [
            ("TRAE_AGENT_SYSTEM_PROMPT", "Expert AI software engineering agent"),
        ]),
        ("Developer Knowledge", [
            ("DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT", "Issue and patch analysis"),
            ("DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT", "Detailed bug report analysis"),
            ("DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT", "Knowledge distillation"),
            ("DEV_KNOWLEDGE_SUMMARY_USER_PROMPT", "Comprehensive issue summary"),
            ("GUIDING_QUESTIONS_PROMPT", "Phase guiding questions extraction"),
        ]),
    ]

    print("\n📋 Complete Prompt Catalog")
    print("=" * 60)

    total_prompts = 0
    for category, prompts in prompts_info:
        print(f"\n{category}:")
        print("-" * len(category))
        for name, description in prompts:
            print(f"• {name}: {description}")
            total_prompts += 1

    print(f"\nTotal: {total_prompts} prompts available")


if __name__ == "__main__":
    demonstrate_prompt_usage()
    create_prompt_summary()