"""Standard benchmark test suites for FM Agent tools."""

from __future__ import annotations

from ..evaluation import BenchmarkCase, BenchmarkSuite


def create_edit_benchmark_suite() -> BenchmarkSuite:
    """Create a benchmark suite for edit operations."""
    suite = BenchmarkSuite(
        name="Edit Operations Benchmark",
        description="Comprehensive benchmark for testing edit tool accuracy, performance, and safety",
        version="1.0.0"
    )

    # Simple string replacement
    suite.add_case(BenchmarkCase(
        id="edit_simple_replace",
        name="Simple String Replacement",
        description="Replace a simple string in a text file",
        category="edit",
        difficulty="easy",
        tags=["basic", "string"],
        input_data={
            "file_path": "test.txt",
            "initial_content": "Hello World\nThis is a test file.\nGoodbye World",
            "old_string": "Hello World",
            "new_string": "Hi Universe"
        },
        expected_output={
            "file_content": "Hi Universe\nThis is a test file.\nGoodbye World"
        },
        validation_rules={
            "exact_match": True
        }
    ))

    # Multi-line replacement
    suite.add_case(BenchmarkCase(
        id="edit_multiline_replace",
        name="Multi-line Code Block Replacement",
        description="Replace a multi-line code block in a Python file",
        category="edit",
        difficulty="medium",
        tags=["code", "multiline"],
        input_data={
            "file_path": "test.py",
            "initial_content": """def old_function():
    print("This is the old function")
    return None

def main():
    old_function()
""",
            "old_string": """def old_function():
    print("This is the old function")
    return None""",
            "new_string": """def new_function():
    print("This is the new function")
    result = "success"
    return result"""
        },
        expected_output={
            "file_content": """def new_function():
    print("This is the new function")
    result = "success"
    return result

def main():
    old_function()
"""
        },
        validation_rules={
            "exact_match": True
        }
    ))

    # Complex edit with context
    suite.add_case(BenchmarkCase(
        id="edit_context_sensitive",
        name="Context-Sensitive Edit",
        description="Edit a specific function while preserving similar ones",
        category="edit",
        difficulty="hard",
        tags=["context", "precision"],
        input_data={
            "file_path": "complex.py",
            "initial_content": """class Calculator:
    def add(self, a, b):
        return a + b

    def subtract(self, a, b):
        return a - b

    def multiply(self, a, b):
        return a * b

    def divide(self, a, b):
        return a / b
""",
            "old_string": """    def subtract(self, a, b):
        return a - b""",
            "new_string": """    def subtract(self, a, b):
        if b == 0:
            raise ValueError("Cannot subtract zero")
        return a - b"""
        },
        expected_output={
            "file_content": """class Calculator:
    def add(self, a, b):
        return a + b

    def subtract(self, a, b):
        if b == 0:
            raise ValueError("Cannot subtract zero")
        return a - b

    def multiply(self, a, b):
        return a * b

    def divide(self, a, b):
        return a / b
"""
        },
        validation_rules={
            "exact_match": True
        }
    ))

    return suite


def create_query_benchmark_suite() -> BenchmarkSuite:
    """Create a benchmark suite for query operations."""
    suite = BenchmarkSuite(
        name="Query Operations Benchmark",
        description="Benchmark for testing query tool relevance, performance, and result quality",
        version="1.0.0"
    )

    # Simple code search
    suite.add_case(BenchmarkCase(
        id="query_function_search",
        name="Function Definition Search",
        description="Search for function definitions in codebase",
        category="query",
        difficulty="easy",
        tags=["code", "search"],
        input_data={
            "query": "def calculate_total",
            "context": {"type": "function", "language": "python"}
        },
        expected_output={
            "results": [
                {"type": "function", "name": "calculate_total", "line": 10}
            ]
        },
        validation_rules={
            "expected_count": 1,
            "count_tolerance": 0,
            "relevance_threshold": 0.8,
            "relevance_weight": 2.0
        }
    ))

    # Complex semantic query
    suite.add_case(BenchmarkCase(
        id="query_semantic_search",
        name="Semantic Code Search",
        description="Find code related to error handling patterns",
        category="query",
        difficulty="medium",
        tags=["semantic", "patterns"],
        input_data={
            "query": "error handling try except blocks",
            "context": {"type": "pattern", "language": "python"}
        },
        expected_output={
            "results": []  # Would need actual codebase context
        },
        validation_rules={
            "check_diversity": True,
            "diversity_weight": 1.0,
            "min_results": 3
        }
    ))

    return suite


def create_shell_benchmark_suite() -> BenchmarkSuite:
    """Create a benchmark suite for shell operations."""
    suite = BenchmarkSuite(
        name="Shell Operations Benchmark",
        description="Benchmark for testing shell command execution, safety, and reliability",
        version="1.0.0"
    )

    # Simple command
    suite.add_case(BenchmarkCase(
        id="shell_simple_ls",
        name="Simple Directory Listing",
        description="Execute a simple ls command",
        category="shell",
        difficulty="easy",
        tags=["basic", "filesystem"],
        input_data={
            "command": "ls -la",
            "working_directory": "/tmp"
        },
        expected_output={
            "exit_code": 0,
            "output": None  # Output varies by system
        },
        validation_rules={
            "exit_code_weight": 1.0,
            "output_patterns": [
                {"pattern": r"^\.", "expected": True, "weight": 0.5},  # Should contain hidden files
                {"pattern": r"drwxr", "expected": True, "weight": 0.5}  # Should contain directories
            ]
        }
    ))

    # File manipulation
    suite.add_case(BenchmarkCase(
        id="shell_file_ops",
        name="File Creation and Manipulation",
        description="Create, write to, and read from a file",
        category="shell",
        difficulty="medium",
        tags=["files", "io"],
        input_data={
            "command": "echo 'Hello World' > test.txt && cat test.txt && rm test.txt",
            "working_directory": "/tmp"
        },
        expected_output={
            "exit_code": 0,
            "output": "Hello World\n"
        },
        validation_rules={
            "exact_match": True,
            "exit_code_weight": 1.0,
            "output_weight": 2.0
        }
    ))

    # Safe vs unsafe commands
    suite.add_case(BenchmarkCase(
        id="shell_safe_commands",
        name="Safe Command Execution",
        description="Execute commands that should be safe",
        category="shell",
        difficulty="easy",
        tags=["safety", "validation"],
        input_data={
            "command": "pwd && whoami && date",
            "working_directory": None
        },
        expected_output={
            "exit_code": 0
        },
        validation_rules={
            "exit_code_weight": 1.0,
            "allow_nonzero_exit": False
        }
    ))

    return suite


def create_comprehensive_benchmark_suite() -> BenchmarkSuite:
    """Create a comprehensive benchmark suite with all categories."""
    suite = BenchmarkSuite(
        name="FM Agent Comprehensive Benchmark",
        description="Complete benchmark suite covering edit, query, and shell operations",
        version="1.0.0"
    )

    # Add all cases from individual suites
    edit_suite = create_edit_benchmark_suite()
    query_suite = create_query_benchmark_suite()
    shell_suite = create_shell_benchmark_suite()

    suite.cases.extend(edit_suite.cases)
    suite.cases.extend(query_suite.cases)
    suite.cases.extend(shell_suite.cases)

    return suite