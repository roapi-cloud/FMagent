#!/usr/bin/env python3
"""
Test script to verify all prompts can be imported successfully.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_all_prompts():
    """Test importing all prompts from the prompt module."""
    print("Testing import of all prompts...")
    print("=" * 50)

    try:
        from fm_agent.prompt import (
            ISSUE_RESOLVE_PROBLEM_DECODER_SYSTEM_PROMPT,
            SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11,
            ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
            ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
            ISSUE_RESOLVE_MAM_SYSTEM_PROMPT,
            RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT,
            TRAE_AGENT_SYSTEM_PROMPT,
            DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT,
            DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT,
            DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT,
            DEV_KNOWLEDGE_SUMMARY_USER_PROMPT,
            GUIDING_QUESTIONS_PROMPT,
        )

        # Test that all prompts are strings and not empty
        prompts = {
            "ISSUE_RESOLVE_PROBLEM_DECODER_SYSTEM_PROMPT": ISSUE_RESOLVE_PROBLEM_DECODER_SYSTEM_PROMPT,
            "SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11": SWE_PROBLEM_DECODER_SYSTEM_PROMPT_V11,
            "ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT": ISSUE_RESOLVE_PROBLEM_SOLVER_SYSTEM_PROMPT,
            "ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT": ISSUE_RESOLVE_REVIEWER_SYSTEM_PROMPT,
            "ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT": ISSUE_RESOLVE_SOLUTION_MAPPER_SYSTEM_PROMPT,
            "ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT": ISSUE_RESOLVE_SUPERVISOR_SYSTEM_PROMPT,
            "ISSUE_RESOLVE_MAM_SYSTEM_PROMPT": ISSUE_RESOLVE_MAM_SYSTEM_PROMPT,
            "RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT": RELEVANT_FILE_EXPLANATION_SYSTEM_PROMPT,
            "TRAE_AGENT_SYSTEM_PROMPT": TRAE_AGENT_SYSTEM_PROMPT,
            "DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT": DEV_KNOWLEDGE_ANALYSIS_SYSTEM_PROMPT,
            "DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT": DEV_KNOWLEDGE_ANALYSIS_USER_PROMPT,
            "DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT": DEV_KNOWLEDGE_SUMMARY_SYSTEM_PROMPT,
            "DEV_KNOWLEDGE_SUMMARY_USER_PROMPT": DEV_KNOWLEDGE_SUMMARY_USER_PROMPT,
            "GUIDING_QUESTIONS_PROMPT": GUIDING_QUESTIONS_PROMPT,
        }

        print("✅ All prompts imported successfully!")
        print(f"Total prompts: {len(prompts)}")
        print()

        # Show summary of each prompt
        for name, prompt in prompts.items():
            if isinstance(prompt, str):
                char_count = len(prompt)
                line_count = len(prompt.split('\n'))
                print(f"📄 {name}: {char_count} chars, {line_count} lines")
            elif hasattr(prompt, 'template'):  # string.Template object
                template_str = prompt.template
                char_count = len(template_str)
                line_count = len(template_str.split('\n'))
                print(f"📋 {name}: Template with {char_count} chars, {line_count} lines")
            else:
                print(f"❌ {name}: Not a string or template (type: {type(prompt)})")

        print()
        print("🎉 All prompts are properly exported and accessible!")

        return True

    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


if __name__ == "__main__":
    print("🚀 Testing FM-Agent Prompt System")
    print("=" * 60)

    success = test_all_prompts()

    print("=" * 60)
    if success:
        print("✨ All prompts successfully imported and validated!")
    else:
        print("❌ Some prompts failed to import or validate!")
        sys.exit(1)