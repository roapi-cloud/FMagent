"""Evaluation framework for FM Agent tools."""

from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from ..tools.base import ToolExecResult


@dataclass
class BenchmarkCase:
    """A single benchmark test case."""
    id: str
    name: str
    description: str
    category: str  # "edit", "query", "shell"
    difficulty: str  # "easy", "medium", "hard"
    tags: List[str] = field(default_factory=list)
    input_data: Dict[str, Any] = field(default_factory=dict)
    expected_output: Optional[Dict[str, Any]] = None
    validation_rules: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricResult:
    """Result of a single metric measurement."""
    name: str
    value: float
    unit: str
    description: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class TestResult:
    """Result of running a single test case."""
    case_id: str
    tool_name: str
    success: bool
    execution_time: float
    metrics: List[MetricResult] = field(default_factory=list)
    output: Optional[ToolExecResult] = None
    error: Optional[str] = None
    validation_score: float = 0.0
    notes: List[str] = field(default_factory=list)


@dataclass
class BenchmarkSuite:
    """A collection of benchmark test cases."""
    name: str
    description: str
    version: str
    cases: List[BenchmarkCase] = field(default_factory=list)

    def add_case(self, case: BenchmarkCase) -> None:
        self.cases.append(case)

    def get_cases_by_category(self, category: str) -> List[BenchmarkCase]:
        return [case for case in self.cases if case.category == category]

    def get_cases_by_difficulty(self, difficulty: str) -> List[BenchmarkCase]:
        return [case for case in self.cases if case.difficulty == difficulty]


class ToolEvaluator(Protocol):
    """Protocol for tool evaluators."""

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate a single benchmark case."""
        ...


class BaseToolEvaluator(ABC):
    """Base class for tool evaluators."""

    def __init__(self, tool_name: str):
        self.tool_name = tool_name

    @abstractmethod
    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate a single benchmark case."""
        pass

    def _measure_execution_time(self, func, *args, **kwargs) -> tuple[Any, float]:
        """Measure execution time of a function."""
        start_time = time.time()
        result = func(*args, **kwargs)
        execution_time = time.time() - start_time
        return result, execution_time

    def _create_metric(self, name: str, value: float, unit: str, description: str) -> MetricResult:
        """Create a metric result."""
        return MetricResult(
            name=name,
            value=value,
            unit=unit,
            description=description,
        )


class BenchmarkRunner:
    """Runner for benchmark test suites."""

    def __init__(self, evaluators: List[ToolEvaluator]):
        self.evaluators = evaluators

    def run_suite(self, suite: BenchmarkSuite, categories: Optional[List[str]] = None) -> Dict[str, List[TestResult]]:
        """Run a benchmark suite and return results grouped by tool."""
        results: Dict[str, List[TestResult]] = {}

        # Filter cases by category if specified
        cases_to_run = suite.cases
        if categories:
            cases_to_run = [case for case in cases_to_run if case.category in categories]

        for evaluator in self.evaluators:
            tool_results = []
            for case in cases_to_run:
                try:
                    result = evaluator.evaluate_case(case)
                    tool_results.append(result)
                except Exception as exc:
                    # Create error result
                    error_result = TestResult(
                        case_id=case.id,
                        tool_name=evaluator.tool_name,
                        success=False,
                        execution_time=0.0,
                        error=str(exc),
                    )
                    tool_results.append(error_result)
            results[evaluator.tool_name] = tool_results

        return results

    def run_single_case(self, case: BenchmarkCase) -> Dict[str, TestResult]:
        """Run a single test case against all evaluators."""
        results = {}
        for evaluator in self.evaluators:
            try:
                result = evaluator.evaluate_case(case)
                results[evaluator.tool_name] = result
            except Exception as exc:
                error_result = TestResult(
                    case_id=case.id,
                    tool_name=evaluator.tool_name,
                    success=False,
                    execution_time=0.0,
                    error=str(exc),
                )
                results[evaluator.tool_name] = error_result
        return results


class ReportGenerator:
    """Generate comparison reports from benchmark results."""

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_markdown_report(self, suite: BenchmarkSuite, results: Dict[str, List[TestResult]]) -> str:
        """Generate a Markdown comparison report."""
        lines = [
            f"# Benchmark Report: {suite.name}",
            f"**Version:** {suite.version}",
            f"**Description:** {suite.description}",
            f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        # Executive summary
        lines.extend(self._generate_executive_summary(results))
        lines.append("")

        # Summary statistics
        lines.extend(self._generate_summary_stats(results))
        lines.append("")

        # Performance comparison charts (ASCII)
        lines.extend(self._generate_performance_charts(results))
        lines.append("")

        # Detailed results by category
        categories = set()
        for tool_results in results.values():
            for result in tool_results:
                # Find the case to get category
                case = next((c for c in suite.cases if c.id == result.case_id), None)
                if case:
                    categories.add(case.category)

        for category in sorted(categories):
            lines.extend(self._generate_category_section(suite, results, category))

        # Error analysis
        lines.extend(self._generate_error_analysis(results))
        lines.append("")

        # Recommendations
        lines.extend(self._generate_recommendations(results))

        # Write to file
        report_path = self.output_dir / f"benchmark_report_{int(time.time())}.md"
        report_path.write_text("\n".join(lines))
        return str(report_path)

    def generate_csv_report(self, suite: BenchmarkSuite, results: Dict[str, List[TestResult]]) -> str:
        """Generate a CSV comparison report."""
        import csv

        csv_path = self.output_dir / f"benchmark_results_{int(time.time())}.csv"

        with open(csv_path, 'w', newline='') as csvfile:
            fieldnames = ['case_id', 'case_name', 'category', 'difficulty', 'tool_name', 'success', 'execution_time', 'validation_score', 'error']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for tool_name, tool_results in results.items():
                for result in tool_results:
                    # Find the case to get metadata
                    case = next((c for c in suite.cases if c.id == result.case_id), None)
                    case_name = case.name if case else result.case_id
                    category = case.category if case else "unknown"
                    difficulty = case.difficulty if case else "unknown"

                    writer.writerow({
                        'case_id': result.case_id,
                        'case_name': case_name,
                        'category': category,
                        'difficulty': difficulty,
                        'tool_name': tool_name,
                        'success': result.success,
                        'execution_time': result.execution_time,
                        'validation_score': result.validation_score,
                        'error': result.error or '',
                    })

        return str(csv_path)

    def _generate_summary_stats(self, results: Dict[str, List[TestResult]]) -> List[str]:
        """Generate summary statistics."""
        lines = ["## Summary Statistics", ""]

        tool_stats = {}
        for tool_name, tool_results in results.items():
            total = len(tool_results)
            successful = sum(1 for r in tool_results if r.success)
            avg_time = sum(r.execution_time for r in tool_results) / total if total > 0 else 0
            avg_score = sum(r.validation_score for r in tool_results) / total if total > 0 else 0

            tool_stats[tool_name] = {
                'total': total,
                'success_rate': successful / total * 100 if total > 0 else 0,
                'avg_time': avg_time,
                'avg_score': avg_score,
            }

        # Create comparison table
        lines.append("| Tool | Success Rate | Avg Time (s) | Avg Score |")
        lines.append("|------|--------------|---------------|-----------|")

        for tool_name, stats in tool_stats.items():
            lines.append(".1f")

        return lines

    def _generate_category_section(self, suite: BenchmarkSuite, results: Dict[str, List[TestResult]], category: str) -> List[str]:
        """Generate a section for a specific category."""
        lines = [f"## {category.title()} Operations", ""]

        # Get cases for this category
        category_cases = [case for case in suite.cases if case.category == category]

        for case in category_cases:
            lines.append(f"### {case.name}")
            lines.append(f"**ID:** {case.id}")
            lines.append(f"**Description:** {case.description}")
            lines.append(f"**Difficulty:** {case.difficulty}")
            lines.append("")

            # Results table for this case
            lines.append("| Tool | Success | Time (s) | Score | Error |")
            lines.append("|------|---------|----------|-------|-------|")

            for tool_name, tool_results in results.items():
                result = next((r for r in tool_results if r.case_id == case.id), None)
                if result:
                    error_short = (result.error[:50] + "...") if result.error and len(result.error) > 50 else (result.error or "")
                    lines.append(f"| {tool_name} | {'✓' if result.success else '✗'} | {result.execution_time:.3f} | {result.validation_score:.2f} | {error_short} |")
                else:
                    lines.append(f"| {tool_name} | - | - | - | No result |")

            lines.append("")

        return lines

    def _generate_executive_summary(self, results: Dict[str, List[TestResult]]) -> List[str]:
        """Generate an executive summary."""
        lines = ["## Executive Summary", ""]

        tool_summaries = []
        for tool_name, tool_results in results.items():
            total = len(tool_results)
            successful = sum(1 for r in tool_results if r.success)
            avg_time = sum(r.execution_time for r in tool_results) / total if total > 0 else 0
            avg_score = sum(r.validation_score for r in tool_results) / total if total > 0 else 0

            tool_summaries.append({
                'name': tool_name,
                'success_rate': successful / total * 100 if total > 0 else 0,
                'avg_time': avg_time,
                'avg_score': avg_score,
                'total_tests': total
            })

        # Sort by success rate descending
        tool_summaries.sort(key=lambda x: (-x['success_rate'], x['avg_time']))

        lines.append("| Rank | Tool | Success Rate | Avg Time | Avg Score | Tests |")
        lines.append("|------|------|--------------|----------|-----------|-------|")

        for i, summary in enumerate(tool_summaries, 1):
            lines.append(f"| {i} | {summary['name']} | {summary['success_rate']:.1f}% | {summary['avg_time']:.3f}s | {summary['avg_score']:.2f} | {summary['total_tests']} |")

        lines.append("")
        lines.append(f"**Best Performing Tool:** {tool_summaries[0]['name']} (Success: {tool_summaries[0]['success_rate']:.1f}%)")
        lines.append(f"**Total Test Cases:** {sum(s['total_tests'] for s in tool_summaries)}")

        return lines

    def _generate_performance_charts(self, results: Dict[str, List[TestResult]]) -> List[str]:
        """Generate ASCII performance charts."""
        lines = ["## Performance Visualization", ""]

        # Success rate bar chart
        lines.append("### Success Rate Comparison")
        lines.append("```")
        max_bar_length = 40

        for tool_name, tool_results in results.items():
            total = len(tool_results)
            successful = sum(1 for r in tool_results if r.success)
            success_rate = successful / total if total > 0 else 0

            bar_length = int(success_rate * max_bar_length)
            bar = "█" * bar_length + "░" * (max_bar_length - bar_length)

            lines.append("25")
        lines.append("```")
        lines.append("")

        # Execution time comparison
        lines.append("### Average Execution Time")
        lines.append("```")

        tool_times = {}
        for tool_name, tool_results in results.items():
            times = [r.execution_time for r in tool_results if r.success]
            avg_time = sum(times) / len(times) if times else 0
            tool_times[tool_name] = avg_time

        max_time = max(tool_times.values()) if tool_times else 1
        for tool_name, avg_time in tool_times.items():
            bar_length = int((avg_time / max_time) * max_bar_length) if max_time > 0 else 0
            bar = "█" * bar_length + "░" * (max_bar_length - bar_length)

            lines.append("25")
        lines.append("```")

        return lines

    def _generate_error_analysis(self, results: Dict[str, List[TestResult]]) -> List[str]:
        """Generate error analysis section."""
        lines = ["## Error Analysis", ""]

        error_counts = defaultdict(int)
        error_messages = defaultdict(list)

        for tool_name, tool_results in results.items():
            for result in tool_results:
                if not result.success and result.error:
                    error_counts[tool_name] += 1
                    error_messages[tool_name].append(result.error[:100])  # Truncate long errors

        if not error_counts:
            lines.append("No errors detected across all tools.")
            return lines

        lines.append("| Tool | Error Count | Common Errors |")
        lines.append("|------|-------------|---------------|")

        for tool_name in results.keys():
            error_count = error_counts[tool_name]
            if error_count > 0:
                # Get most common error patterns
                errors = error_messages[tool_name]
                common_errors = self._extract_common_errors(errors)
                common_str = "; ".join(common_errors[:2])  # Show top 2
            else:
                common_str = "None"

            lines.append(f"| {tool_name} | {error_count} | {common_str} |")

        return lines

    def _extract_common_errors(self, errors: List[str]) -> List[str]:
        """Extract common error patterns."""
        if not errors:
            return []

        # Simple frequency analysis
        error_freq = defaultdict(int)
        for error in errors:
            # Normalize error message
            normalized = error.lower().strip()
            # Take first 50 chars as pattern
            pattern = normalized[:50]
            error_freq[pattern] += 1

        # Return most common patterns
        sorted_patterns = sorted(error_freq.items(), key=lambda x: x[1], reverse=True)
        return [pattern for pattern, _ in sorted_patterns[:3]]

    def _generate_recommendations(self, results: Dict[str, List[TestResult]]) -> List[str]:
        """Generate recommendations based on results."""
        lines = ["## Recommendations", ""]

        # Calculate tool rankings
        tool_stats = {}
        for tool_name, tool_results in results.items():
            total = len(tool_results)
            successful = sum(1 for r in tool_results if r.success)
            avg_time = sum(r.execution_time for r in tool_results) / total if total > 0 else 0
            avg_score = sum(r.validation_score for r in tool_results) / total if total > 0 else 0

            tool_stats[tool_name] = {
                'success_rate': successful / total if total > 0 else 0,
                'avg_time': avg_time,
                'avg_score': avg_score,
            }

        if not tool_stats:
            lines.append("Insufficient data for recommendations.")
            return lines

        # Find best overall tool
        best_tool = max(tool_stats.items(),
                       key=lambda x: (x[1]['success_rate'], -x[1]['avg_time'], x[1]['avg_score']))

        lines.append(f"**Primary Recommendation:** Use `{best_tool[0]}` for general operations.")
        lines.append(f"- Success Rate: {best_tool[1]['success_rate']:.1%}")
        lines.append(f"- Average Time: {best_tool[1]['avg_time']:.3f}s")
        lines.append("")

        # Specific recommendations
        recommendations = []

        # Speed recommendation
        fastest_tool = min(tool_stats.items(), key=lambda x: x[1]['avg_time'])
        if fastest_tool[0] != best_tool[0]:
            recommendations.append(f"For speed-critical operations, consider `{fastest_tool[0]}` (avg: {fastest_tool[1]['avg_time']:.3f}s)")

        # Quality recommendation
        quality_tool = max(tool_stats.items(), key=lambda x: x[1]['avg_score'])
        if quality_tool[0] != best_tool[0]:
            recommendations.append(f"For quality-critical operations, consider `{quality_tool[0]}` (avg score: {quality_tool[1]['avg_score']:.2f})")

        if recommendations:
            lines.append("**Specific Recommendations:**")
            for rec in recommendations:
                lines.append(f"- {rec}")
        else:
            lines.append("All tools perform similarly - no specific recommendations needed.")

        return lines