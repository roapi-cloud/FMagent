"""Edit tool evaluators for benchmark testing."""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import BaseToolEvaluator, BenchmarkCase, MetricResult, TestResult
from ..tools.edit_core import EditKernel


class EditToolEvaluator(BaseToolEvaluator):
    """Evaluator for edit tools."""

    def __init__(self, tool_name: str, edit_kernel: EditKernel):
        super().__init__(tool_name)
        self.edit_kernel = edit_kernel

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate an edit benchmark case."""
        start_time = time.time()

        try:
            # Extract parameters from case
            file_path = case.input_data.get('file_path')
            old_string = case.input_data.get('old_string')
            new_string = case.input_data.get('new_string')
            expected_content = case.expected_output.get('file_content') if case.expected_output else None

            if not all([file_path, old_string is not None, new_string is not None]):
                raise ValueError("Missing required parameters: file_path, old_string, new_string")

            # Create a temporary file for testing
            test_file = self._create_test_file(file_path, case.input_data.get('initial_content', ''))

            # Execute the edit
            result = self.edit_kernel.replace_string(
                file_path=str(test_file),
                old_string=old_string,
                new_string=new_string
            )

            execution_time = time.time() - start_time

            # Validate the result
            validation_score = self._validate_edit_result(test_file, expected_content, case.validation_rules)

            # Calculate metrics
            metrics = self._calculate_edit_metrics(
                old_string, new_string, result, execution_time
            )

            # Clean up
            test_file.unlink(missing_ok=True)

            return TestResult(
                case_id=case.id,
                tool_name=self.tool_name,
                success=result.success,
                execution_time=execution_time,
                metrics=metrics,
                output=result,
                validation_score=validation_score,
            )

        except Exception as exc:
            execution_time = time.time() - start_time
            return TestResult(
                case_id=case.id,
                tool_name=self.tool_name,
                success=False,
                execution_time=execution_time,
                error=str(exc),
            )

    def _create_test_file(self, original_path: str, initial_content: str) -> Path:
        """Create a temporary test file with initial content."""
        # Create a unique test file name
        test_dir = Path("/tmp/fm_agent_benchmarks")
        test_dir.mkdir(exist_ok=True)

        # Use original filename but in test directory
        original_name = Path(original_path).name
        test_file = test_dir / f"test_{original_name}"

        test_file.write_text(initial_content)
        return test_file

    def _validate_edit_result(self, file_path: Path, expected_content: Optional[str],
                            validation_rules: Dict[str, Any]) -> float:
        """Validate the edit result and return a score (0.0 to 1.0)."""
        if not file_path.exists():
            return 0.0

        actual_content = file_path.read_text()

        if expected_content is None:
            # If no expected content, just check if file exists and has content
            return 1.0 if actual_content.strip() else 0.0

        # Exact match validation
        if validation_rules.get('exact_match', True):
            return 1.0 if actual_content == expected_content else 0.0

        # Similarity-based validation
        if 'similarity_threshold' in validation_rules:
            threshold = validation_rules['similarity_threshold']
            similarity = self._calculate_similarity(actual_content, expected_content)
            return 1.0 if similarity >= threshold else similarity

        # Pattern-based validation
        if 'patterns' in validation_rules:
            patterns = validation_rules['patterns']
            return self._validate_patterns(actual_content, patterns)

        # Default: exact match
        return 1.0 if actual_content == expected_content else 0.0

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using difflib."""
        return difflib.SequenceMatcher(None, text1, text2).ratio()

    def _validate_patterns(self, content: str, patterns: List[Dict[str, Any]]) -> float:
        """Validate content against pattern rules."""
        score = 0.0
        total_weight = 0.0

        for pattern_rule in patterns:
            pattern = pattern_rule.get('pattern', '')
            expected = pattern_rule.get('expected', True)
            weight = pattern_rule.get('weight', 1.0)

            matches = bool(re.search(pattern, content, re.MULTILINE | re.DOTALL))
            if matches == expected:
                score += weight
            total_weight += weight

        return score / total_weight if total_weight > 0 else 0.0

    def _calculate_edit_metrics(self, old_string: str, new_string: str,
                              result: Any, execution_time: float) -> List[MetricResult]:
        """Calculate various metrics for the edit operation."""
        metrics = []

        # Basic metrics
        metrics.append(self._create_metric(
            "execution_time", execution_time, "seconds",
            "Time taken to execute the edit operation"
        ))

        # Content metrics
        old_length = len(old_string)
        new_length = len(new_string)
        change_ratio = abs(new_length - old_length) / max(old_length, new_length) if max(old_length, new_length) > 0 else 0

        metrics.append(self._create_metric(
            "change_ratio", change_ratio, "ratio",
            "Ratio of content change (0.0 = no change, 1.0 = complete replacement)"
        ))

        # Line-based metrics
        old_lines = old_string.count('\n') + 1
        new_lines = new_string.count('\n') + 1

        metrics.append(self._create_metric(
            "line_change_count", abs(new_lines - old_lines), "lines",
            "Number of lines added/removed"
        ))

        # Success indicator
        success_value = 1.0 if result and getattr(result, 'success', False) else 0.0
        metrics.append(self._create_metric(
            "operation_success", success_value, "boolean",
            "Whether the edit operation completed successfully"
        ))

        return metrics


class EditAccuracyEvaluator(BaseToolEvaluator):
    """Evaluator focused on edit accuracy metrics."""

    def __init__(self, tool_name: str, edit_kernel: EditKernel):
        super().__init__(tool_name)
        self.edit_kernel = edit_kernel

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate edit accuracy for a benchmark case."""
        # Similar to EditToolEvaluator but with more detailed accuracy metrics
        result = EditToolEvaluator(self.tool_name, self.edit_kernel).evaluate_case(case)

        # Add additional accuracy-focused metrics
        if result.success and result.output:
            accuracy_metrics = self._calculate_accuracy_metrics(
                case.input_data,
                result.output,
                case.expected_output or {}
            )
            result.metrics.extend(accuracy_metrics)

        return result

    def _calculate_accuracy_metrics(self, input_data: Dict[str, Any],
                                  output: Any, expected: Dict[str, Any]) -> List[MetricResult]:
        """Calculate detailed accuracy metrics."""
        metrics = []

        # Precision: how much of the change was correct
        # Recall: how much of the expected change was made
        # These would require more sophisticated analysis

        # For now, add basic accuracy indicators
        if 'expected_changes' in expected:
            expected_changes = expected['expected_changes']
            # This would need actual implementation based on diff analysis
            pass

        return metrics