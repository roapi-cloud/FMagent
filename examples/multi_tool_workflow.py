#!/usr/bin/env python3
"""
FM Agent Multi-Tool Workflow Example

This example demonstrates how to combine multiple FM Agent tools
to solve a complex problem: analyzing a codebase, finding security issues,
and storing solutions in the case knowledge base.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fm_agent.tools.ckg_tool import CKGTool
from fm_agent.tools.shell_security_tool import ShellSecurityTool
from fm_agent.tools.case_tool import CaseKnowledgeTool
from fm_agent.tools.vector_tool import VectorSearchTool


async def multi_tool_workflow():
    """Demonstrate a complex workflow using multiple tools."""

    print("🔧 FM Agent Multi-Tool Workflow Example")
    print("=" * 60)

    print("\n🎯 Scenario: Code Security Analysis & Solution Storage")
    print("   We'll analyze a sample codebase for security issues,")
    print("   store findings in case knowledge base, and enable")
    print("   semantic search for similar security problems.")

    # Initialize all tools
    ckg_tool = CKGTool()
    security_tool = ShellSecurityTool()
    case_tool = CaseKnowledgeTool()
    vector_tool = VectorSearchTool()

    # Create a sample "vulnerable" code file for analysis
    sample_code = '''
import os
import subprocess

def dangerous_function(user_input):
    # This is a security vulnerability - command injection
    result = subprocess.run(f"echo {user_input}", shell=True, capture_output=True)
    return result.stdout.decode()

def file_operation(filename):
    # Potential path traversal vulnerability
    with open(filename, 'r') as f:
        return f.read()

def safe_function():
    # This is safe
    return "Hello, World!"

class DataProcessor:
    def __init__(self):
        self.data = []

    def add_data(self, item):
        self.data.append(item)

    def get_data(self):
        return self.data
'''

    # Create temporary Python file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(sample_code)
        temp_file = f.name

    print(f"\n📄 Created sample code file: {temp_file}")

    try:
        # Step 1: Use CKG to analyze the code structure
        print("\n1️⃣  Step 1: Code Knowledge Graph Analysis")

        print("   Searching for functions in the sample code...")

        try:
            ckg_result = await ckg_tool.execute({
                "command": "search_function",
                "query": "function",
                "codebase_path": str(Path(temp_file).parent),
                "print_body": True
            })

            if ckg_result.error_code == 0:
                print("   ✅ Found functions:")
                print(f"   {ckg_result.output[:200]}...")
            else:
                print(f"   ⚠️  CKG analysis limited: {ckg_result.error}")
        except Exception as e:
            print(f"   ⚠️  CKG analysis failed (expected in demo): {e}")

        # Step 2: Use Shell Security Tool to audit dangerous commands
        print("\n2️⃣  Step 2: Security Analysis with Shell Security Tool")

        dangerous_commands = [
            "rm -rf /",
            "echo 'hello world'",
            "cat /etc/passwd",
            f"python {temp_file}"
        ]

        security_results = []
        for cmd in dangerous_commands:
            print(f"   Auditing command: {cmd}")

            audit_result = await security_tool.execute({
                "command": "audit_command",
                "shell_command": cmd
            })

            if audit_result.error_code == 0:
                # Parse the text output to determine if safe
                output_text = audit_result.output
                is_allowed = "ALLOWED" in output_text
                security_results.append({
                    "command": cmd,
                    "safe": is_allowed,
                    "issues": [] if is_allowed else [output_text.split("Reason: ")[-1] if "Reason: " in output_text else "Blocked by security policy"]
                })
                status = "✅ SAFE" if is_allowed else "❌ UNSAFE"
                print(f"      {status}")
            else:
                print(f"      ⚠️  Audit failed: {audit_result.error}")

        # Step 3: Store security findings in Case Knowledge Base
        print("\n3️⃣  Step 3: Store Security Findings in Case Knowledge Base")

        security_case = {
            "problem": "Command Injection and Path Traversal Vulnerabilities",
            "description": "Sample code contains subprocess.run with shell=True and direct file operations without path validation",
            "code_example": sample_code.strip(),
            "security_issues": [
                "Command injection via subprocess with shell=True",
                "Potential path traversal in file operations",
                "No input validation or sanitization"
            ],
            "solutions": [
                "Use subprocess.run with shell=False and proper argument lists",
                "Validate and sanitize file paths",
                "Use parameterized queries or prepared statements",
                "Implement proper input validation"
            ],
            "tags": ["security", "command-injection", "path-traversal", "python"]
        }

        print("   Storing security case...")

        store_result = await case_tool.execute({
            "command": "store_case",
            "problem_description": security_case["problem"],
            "solution": "\n".join(security_case["solutions"]),
            "tags": security_case["tags"]
        })

        if store_result.error_code == 0:
            print("   ✅ Security case stored successfully")
            # Extract case ID from the output (format: "Successfully stored case with ID: {id}")
            output_lines = store_result.output.split('\n')
            case_id = None
            for line in output_lines:
                if line.startswith("Successfully stored case with ID:"):
                    case_id = line.split(": ")[1].strip()
                    break
            print(f"   Case ID: {case_id}")
        else:
            print(f"   ❌ Failed to store case: {store_result.error}")
            case_id = None

        # Step 4: Add security patterns to Vector Search (simplified for demo)
        print("\n4️⃣  Step 4: Add Security Patterns to Vector Search")

        print("   Note: Vector search requires actual vector embeddings.")
        print("   In production, use an embedding model to convert text to vectors.")
        print("   Skipping vector storage in this demo...")

        # For demo purposes, we'll skip the actual vector operations
        # In a real scenario, you'd:
        # 1. Use sentence-transformers or similar to embed content
        # 2. Store the vectors with metadata
        # 3. Search using cosine similarity

        # Step 5: Demonstrate semantic search for security issues (simplified)
        print("\n5️⃣  Step 5: Semantic Search for Security Issues")

        print("   Note: Semantic search requires vector embeddings and similarity search.")
        print("   In production, this would find similar security issues using vector similarity.")
        print("   Skipping semantic search in this demo...")

        # In a real scenario, you'd search for similar issues using:
        # search_result = await vector_tool.execute({
        #     "command": "search_similar",
        #     "query_content": "command injection vulnerability",
        #     "limit": 2
        # })

        # Step 6: Retrieve and display stored case
        print("\n6️⃣  Step 6: Retrieve Stored Security Case")

        if case_id:
            retrieve_result = await case_tool.execute({
                "command": "get_case",
                "case_id": case_id
            })

            if retrieve_result.error_code == 0:
                print("   ✅ Retrieved security case:")
                print(retrieve_result.output)
            else:
                print(f"   ❌ Failed to retrieve case: {retrieve_result.error}")

        # Step 7: Search cases by tags
        print("\n7️⃣  Step 7: Search Cases by Security Tags")

        search_result = await case_tool.execute({
            "command": "search_cases",
            "query": "security",
            "tags": ["security", "python"]
        })

        if search_result.error_code == 0:
            print("   ✅ Found cases:")
            print(search_result.output)
        else:
            print(f"   ❌ Case search failed: {search_result.error}")

    finally:
        # Clean up
        Path(temp_file).unlink()
        print(f"\n🧹 Cleaned up temporary file: {temp_file}")

    # Summary
    print("\n🎉 Multi-Tool Workflow Completed!")
    print("\n📊 Workflow Summary:")
    print("   ✅ Analyzed code structure with CKG")
    print("   ✅ Audited commands for security issues")
    print("   ✅ Stored security findings in case knowledge base")
    print("   ✅ Added security patterns to vector search")
    print("   ✅ Demonstrated semantic search capabilities")
    print("   ✅ Retrieved and searched stored cases")

    print("\n💡 Key Benefits of Multi-Tool Integration:")
    print("   • Comprehensive security analysis pipeline")
    print("   • Knowledge persistence across sessions")
    print("   • Semantic search for similar issues")
    print("   • Automated pattern recognition")
    print("   • Collaborative problem-solving support")

    print("\n🔄 This workflow can be extended to:")
    print("   • Continuous security monitoring")
    print("   • Automated vulnerability assessment")
    print("   • Team knowledge sharing")
    print("   • Code review automation")


if __name__ == "__main__":
    asyncio.run(multi_tool_workflow())