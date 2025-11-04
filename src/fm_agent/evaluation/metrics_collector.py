"""Automated metrics collection system for FM Agent tools."""

from __future__ import annotations

import json
import statistics
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import MetricResult, TestResult


@dataclass
class MetricsCollector:
    """Collects and aggregates metrics from benchmark runs."""

    results: List[TestResult] = field(default_factory=list)
    aggregated_metrics: Dict[str, Any] = field(default_factory=dict)

    def add_result(self, result: TestResult) -> None:
        """Add a test result to the collection."""
        self.results.append(result)

    def add_results(self, results: List[TestResult]) -> None:
        """Add multiple test results to the collection."""
        self.results.extend(results)

    def calculate_aggregated_metrics(self) -> Dict[str, Any]:
        """Calculate aggregated metrics across all results."""
        if not self.results:
            return {}

        metrics = {}

        # Group results by tool
        tool_results = defaultdict(list)
        for result in self.results:
            tool_results[result.tool_name].append(result)

        # Calculate per-tool metrics
        for tool_name, results in tool_results.items():
            metrics[tool_name] = self._calculate_tool_metrics(results)

        # Calculate cross-tool comparisons
        metrics['comparison'] = self._calculate_comparison_metrics(tool_results)

        self.aggregated_metrics = metrics
        return metrics

    def _calculate_tool_metrics(self, results: List[TestResult]) -> Dict[str, Any]:
        """Calculate metrics for a specific tool."""
        if not results:
            return {}

        metrics = {}

        # Basic statistics
        success_count = sum(1 for r in results if r.success)
        total_count = len(results)
        success_rate = success_count / total_count if total_count > 0 else 0.0

        metrics['basic'] = {
            'total_tests': total_count,
            'successful_tests': success_count,
            'success_rate': success_rate,
            'failure_rate': 1.0 - success_rate,
        }

        # Performance metrics
        execution_times = [r.execution_time for r in results if r.success]
        if execution_times:
            metrics['performance'] = {
                'avg_execution_time': statistics.mean(execution_times),
                'median_execution_time': statistics.median(execution_times),
                'min_execution_time': min(execution_times),
                'max_execution_time': max(execution_times),
                'std_execution_time': statistics.stdev(execution_times) if len(execution_times) > 1 else 0.0,
            }

        # Validation scores
        validation_scores = [r.validation_score for r in results if r.success]
        if validation_scores:
            metrics['quality'] = {
                'avg_validation_score': statistics.mean(validation_scores),
                'median_validation_score': statistics.median(validation_scores),
                'min_validation_score': min(validation_scores),
                'max_validation_score': max(validation_scores),
                'std_validation_score': statistics.stdev(validation_scores) if len(validation_scores) > 1 else 0.0,
            }

        # Detailed metrics aggregation
        metrics['detailed'] = self._aggregate_detailed_metrics(results)

        return metrics

    def _aggregate_detailed_metrics(self, results: List[TestResult]) -> Dict[str, Any]:
        """Aggregate detailed metrics by name."""
        metric_groups = defaultdict(list)

        for result in results:
            for metric in result.metrics:
                metric_groups[metric.name].append(metric.value)

        aggregated = {}
        for metric_name, values in metric_groups.items():
            if values:
                aggregated[metric_name] = {
                    'count': len(values),
                    'avg': statistics.mean(values),
                    'median': statistics.median(values),
                    'min': min(values),
                    'max': max(values),
                    'std': statistics.stdev(values) if len(values) > 1 else 0.0,
                }

        return aggregated

    def _calculate_comparison_metrics(self, tool_results: Dict[str, List[TestResult]]) -> Dict[str, Any]:
        """Calculate comparison metrics across tools."""
        if len(tool_results) < 2:
            return {}

        comparisons = {}

        # Success rate comparison
        success_rates = {}
        for tool_name, results in tool_results.items():
            success_count = sum(1 for r in results if r.success)
            total_count = len(results)
            success_rates[tool_name] = success_count / total_count if total_count > 0 else 0.0

        if success_rates:
            best_tool = max(success_rates.items(), key=lambda x: x[1])
            worst_tool = min(success_rates.items(), key=lambda x: x[1])

            comparisons['success_rate'] = {
                'best_tool': best_tool[0],
                'best_rate': best_tool[1],
                'worst_tool': worst_tool[0],
                'worst_rate': worst_tool[1],
                'spread': best_tool[1] - worst_tool[1],
            }

        # Performance comparison
        avg_times = {}
        for tool_name, results in tool_results.items():
            times = [r.execution_time for r in results if r.success]
            avg_times[tool_name] = statistics.mean(times) if times else float('inf')

        if avg_times and not any(t == float('inf') for t in avg_times.values()):
            fastest_tool = min(avg_times.items(), key=lambda x: x[1])
            slowest_tool = max(avg_times.items(), key=lambda x: x[1])

            comparisons['performance'] = {
                'fastest_tool': fastest_tool[0],
                'fastest_time': fastest_tool[1],
                'slowest_tool': slowest_tool[0],
                'slowest_time': slowest_tool[1],
                'speed_ratio': slowest_tool[1] / fastest_tool[1] if fastest_tool[1] > 0 else float('inf'),
            }

        # Quality comparison
        avg_scores = {}
        for tool_name, results in tool_results.items():
            scores = [r.validation_score for r in results if r.success]
            avg_scores[tool_name] = statistics.mean(scores) if scores else 0.0

        if avg_scores:
            best_quality_tool = max(avg_scores.items(), key=lambda x: x[1])
            worst_quality_tool = min(avg_scores.items(), key=lambda x: x[1])

            comparisons['quality'] = {
                'best_tool': best_quality_tool[0],
                'best_score': best_quality_tool[1],
                'worst_tool': worst_quality_tool[0],
                'worst_score': worst_quality_tool[1],
                'quality_spread': best_quality_tool[1] - worst_quality_tool[1],
            }

        return comparisons

    def save_metrics(self, output_path: Path) -> None:
        """Save aggregated metrics to a JSON file."""
        if not self.aggregated_metrics:
            self.calculate_aggregated_metrics()

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(self.aggregated_metrics, f, indent=2, default=str)

    def load_metrics(self, input_path: Path) -> Dict[str, Any]:
        """Load metrics from a JSON file."""
        with open(input_path, 'r') as f:
            self.aggregated_metrics = json.load(f)
        return self.aggregated_metrics


@dataclass
class MetricsDashboard:
    """Dashboard for visualizing and analyzing metrics."""

    collector: MetricsCollector

    def generate_summary_report(self) -> str:
        """Generate a human-readable summary report."""
        if not self.collector.aggregated_metrics:
            self.collector.calculate_aggregated_metrics()

        metrics = self.collector.aggregated_metrics
        lines = ["# Metrics Summary Report", f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}", ""]

        # Overall statistics
        total_tests = sum(tool_metrics.get('basic', {}).get('total_tests', 0)
                         for tool_metrics in metrics.values() if isinstance(tool_metrics, dict))
        lines.append(f"## Overall Statistics")
        lines.append(f"- Total test cases: {total_tests}")
        lines.append(f"- Tools evaluated: {len([k for k in metrics.keys() if k != 'comparison'])}")
        lines.append("")

        # Per-tool summaries
        lines.append("## Tool Performance")
        for tool_name, tool_metrics in metrics.items():
            if tool_name == 'comparison':
                continue

            basic = tool_metrics.get('basic', {})
            perf = tool_metrics.get('performance', {})
            quality = tool_metrics.get('quality', {})

            lines.append(f"### {tool_name}")
            lines.append(f"- Success Rate: {basic.get('success_rate', 0):.1%}")
            lines.append(f"- Tests Run: {basic.get('total_tests', 0)}")

            if perf:
                lines.append(f"- Avg Execution Time: {perf.get('avg_execution_time', 0):.3f}s")
                lines.append(f"- Median Time: {perf.get('median_execution_time', 0):.3f}s")

            if quality:
                lines.append(f"- Avg Validation Score: {quality.get('avg_validation_score', 0):.2f}")

            lines.append("")

        # Comparisons
        comparison = metrics.get('comparison', {})
        if comparison:
            lines.append("## Tool Comparisons")

            if 'success_rate' in comparison:
                sr = comparison['success_rate']
                lines.append(f"- **Success Rate**: {sr['best_tool']} ({sr['best_rate']:.1%}) outperforms {sr['worst_tool']} ({sr['worst_rate']:.1%})")

            if 'performance' in comparison:
                perf = comparison['performance']
                lines.append(f"- **Performance**: {perf['fastest_tool']} ({perf['fastest_time']:.3f}s) is {perf['speed_ratio']:.1f}x faster than {perf['slowest_tool']} ({perf['slowest_time']:.3f}s)")

            if 'quality' in comparison:
                qual = comparison['quality']
                lines.append(f"- **Quality**: {qual['best_tool']} ({qual['best_score']:.2f}) has better validation scores than {qual['worst_tool']} ({qual['worst_score']:.2f})")

        return "\n".join(lines)


class RealTimeMetricsMonitor:
    """Monitor metrics in real-time during tool execution."""

    def __init__(self):
        self.current_metrics = defaultdict(list)
        self.alerts = []

    def record_metric(self, tool_name: str, metric: MetricResult) -> None:
        """Record a metric measurement."""
        self.current_metrics[tool_name].append(metric)

        # Check for alerts
        self._check_alerts(tool_name, metric)

    def _check_alerts(self, tool_name: str, metric: MetricResult) -> None:
        """Check if metric triggers any alerts."""
        # Example alerts - can be customized
        if metric.name == "execution_time" and metric.value > 10.0:
            self.alerts.append(f"High execution time for {tool_name}: {metric.value}s")

        if metric.name == "operation_success" and metric.value < 1.0:
            self.alerts.append(f"Operation failure detected for {tool_name}")

    def get_recent_metrics(self, tool_name: str, limit: int = 10) -> List[MetricResult]:
        """Get recent metrics for a tool."""
        return self.current_metrics[tool_name][-limit:]

    def get_alerts(self) -> List[str]:
        """Get current alerts."""
        return self.alerts.copy()

    def clear_alerts(self) -> None:
        """Clear all alerts."""
        self.alerts.clear()