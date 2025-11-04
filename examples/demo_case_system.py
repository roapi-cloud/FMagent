#!/usr/bin/env python3
"""Demo script for the case knowledge base system."""

import asyncio
import sys
from pathlib import Path
import tempfile
import shutil

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from fm_agent.tools.case import ProblemCase, FileCaseProvider


async def demo_case_system():
    """Demonstrate the case knowledge base functionality."""

    # Create temporary storage directory
    temp_dir = tempfile.mkdtemp()
    print(f"Using temporary storage: {temp_dir}")

    try:
        # Initialize the case provider
        provider = FileCaseProvider(storage_path=temp_dir)

        # Create some sample cases
        cases = [
            ProblemCase(
                id="python-import-error",
                problem_description="Python module import error: ModuleNotFoundError",
                solution="Check if the module is installed with 'pip list'. If not, install it with 'pip install <module_name>'. Also verify the module name and Python path.",
                tags=["python", "import", "error", "pip"]
            ),
            ProblemCase(
                id="javascript-async-await",
                problem_description="JavaScript async function not waiting for promise resolution",
                solution="Ensure you're using 'await' keyword before async operations. Check that the function is declared as 'async' and that you're properly handling promise rejections with try/catch.",
                tags=["javascript", "async", "promise", "await"]
            ),
            ProblemCase(
                id="git-merge-conflict",
                problem_description="Git merge conflict during pull operation",
                solution="Use 'git status' to see conflicted files. Edit the files to resolve conflicts by choosing which changes to keep. Use 'git add <file>' to stage resolved files, then 'git commit' to complete the merge.",
                tags=["git", "merge", "conflict", "version-control"]
            ),
            ProblemCase(
                id="database-connection-error",
                problem_description="Database connection timeout error",
                solution="Check database server status and network connectivity. Verify connection string parameters (host, port, credentials). Ensure database server is running and accepting connections.",
                tags=["database", "connection", "timeout", "network"]
            )
        ]

        print("\n=== Storing Cases ===")
        for case in cases:
            success = await provider.store_case(case)
            print(f"Stored case '{case.id}': {success}")

        print("\n=== Retrieving Specific Case ===")
        case = await provider.get_case("python-import-error")
        if case:
            print(f"Retrieved: {case.problem_description[:50]}...")
            print(f"Solution: {case.solution[:100]}...")

        print("\n=== Searching Cases ===")
        # Search for Python-related cases
        results = await provider.search_cases("Python", limit=5)
        print(f"Found {len(results)} Python-related cases:")
        for case in results:
            print(f"  - {case.id}: {case.problem_description[:40]}...")

        # Search by tags
        results = await provider.search_cases("", tags=["javascript"], limit=5)
        print(f"Found {len(results)} JavaScript-tagged cases:")
        for case in results:
            print(f"  - {case.id}: {case.problem_description[:40]}...")

        print("\n=== Listing All Cases ===")
        all_cases = await provider.list_cases(limit=10)
        print(f"Total cases in system: {len(all_cases)}")
        for case in all_cases:
            print(f"  - {case.id} ({', '.join(case.tags)})")

        print("\n=== Updating a Case ===")
        updates = {
            "solution": "Enhanced solution: " + cases[0].solution,
            "tags": cases[0].tags + ["enhanced"]
        }
        success = await provider.update_case("python-import-error", updates)
        print(f"Updated case: {success}")

        # Verify update
        updated_case = await provider.get_case("python-import-error")
        if updated_case:
            print(f"Updated tags: {updated_case.tags}")

        print("\n=== Finding Similar Cases ===")
        similar = await provider.find_similar_cases("module not found in Python", limit=3)
        print(f"Found {len(similar)} similar cases:")
        for case in similar:
            print(f"  - {case.id} (score: {case.similarity_score})")

        print("\n=== Demo completed successfully! ===")

    finally:
        # Clean up temporary directory
        shutil.rmtree(temp_dir)
        print(f"Cleaned up temporary storage: {temp_dir}")


if __name__ == "__main__":
    asyncio.run(demo_case_system())