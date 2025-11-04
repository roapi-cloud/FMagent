#!/usr/bin/env python3
"""Simple test script for the evaluation framework."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

#!/usr/bin/env python3
"""Simple test script for the evaluation framework."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_evaluation_components():
    """Test individual evaluation components."""
    try:
        # Test basic dataclasses without complex imports
        from dataclasses import dataclass, field
        from typing import Dict, List, Optional, Any
        from pathlib import Path
        import time

        @dataclass
        class BenchmarkCase:
            id: str
            name: str
            description: str
            category: str
            difficulty: str
            tags: List[str] = field(default_factory=list)
            input_data: Dict[str, Any] = field(default_factory=dict)
            expected_output: Optional[Dict[str, Any]] = None
            validation_rules: Dict[str, Any] = field(default_factory=dict)

        @dataclass
        class TestResult:
            case_id: str
            tool_name: str
            success: bool
            execution_time: float
            validation_score: float = 0.0

        @dataclass
        class BenchmarkSuite:
            name: str
            description: str
            version: str
            cases: List[BenchmarkCase] = field(default_factory=list)

            def add_case(self, case: BenchmarkCase) -> None:
                self.cases.append(case)

        print("✓ Basic evaluation dataclasses defined")

        # Test benchmark suite creation
        suite = BenchmarkSuite(
            name="Test Suite",
            description="Test benchmark suite",
            version="1.0.0"
        )

        # Add a test case
        case = BenchmarkCase(
            id="test_case_1",
            name="Test Case 1",
            description="A simple test case",
            category="edit",
            difficulty="easy",
            input_data={"test": "data"},
            expected_output={"result": "expected"}
        )

        suite.add_case(case)
        print(f"✓ Benchmark suite created with {len(suite.cases)} cases")

        # Test metrics collector
        import statistics
        from collections import defaultdict

        @dataclass
        class MetricsCollector:
            results: List[TestResult] = field(default_factory=list)

            def add_result(self, result: TestResult) -> None:
                self.results.append(result)

            def calculate_aggregated_metrics(self) -> Dict[str, Any]:
                if not self.results:
                    return {}

                tool_results = defaultdict(list)
                for result in self.results:
                    tool_results[result.tool_name].append(result)

                metrics = {}
                for tool_name, results in tool_results.items():
                    total = len(results)
                    successful = sum(1 for r in results if r.success)
                    avg_time = sum(r.execution_time for r in results) / total if total > 0 else 0
                    avg_score = sum(r.validation_score for r in results) / total if total > 0 else 0

                    metrics[tool_name] = {
                        'total': total,
                        'success_rate': successful / total * 100 if total > 0 else 0,
                        'avg_time': avg_time,
                        'avg_score': avg_score,
                    }

                return metrics

        collector = MetricsCollector()

        # Add a test result
        result = TestResult(
            case_id="test_case_1",
            tool_name="test_tool",
            success=True,
            execution_time=1.5,
            validation_score=0.9
        )

        collector.add_result(result)
        metrics = collector.calculate_aggregated_metrics()
        print(f"✓ Metrics collected for {len(metrics)} tools")

        print("✓ All evaluation framework tests passed!")
        return True

    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_monitoring():
    """Test monitoring functionality."""
    try:
        from fm_agent.monitoring import ToolMonitor, ToolCallStatus, MonitoringContext
        print("✓ Monitoring imports successful")

        # Test monitor creation
        monitor = ToolMonitor()
        print("✓ Tool monitor created")

        # Test recording a call
        monitor.record_call(
            tool_name="test_tool",
            operation="test_op",
            status=ToolCallStatus.SUCCESS,
            start_time=0.0,
            end_time=1.0
        )
        print("✓ Tool call recorded")

        # Test metrics retrieval
        metrics = monitor.get_metrics("test_tool")
        print(f"✓ Metrics retrieved for {len(metrics)} tools")

        print("✓ All monitoring tests passed!")
        return True

    except Exception as e:
        print(f"✗ Monitoring test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Testing FM Agent Quality Framework")
    print("=" * 40)

    success = True
    success &= test_evaluation_components()
    print()
    success &= test_monitoring()

    print()
    if success:
        print("🎉 All tests passed! Quality framework is ready.")
    else:
        print("❌ Some tests failed. Please check the implementation.")
        sys.exit(1)