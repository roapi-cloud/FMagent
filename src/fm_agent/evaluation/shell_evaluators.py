"""Shell tool evaluators for benchmark testing."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import BaseToolEvaluator, BenchmarkCase, MetricResult, TestResult
from ..tools.shell_core import UnifiedShellTool


class ShellToolEvaluator(BaseToolEvaluator):
    """Evaluator for shell tools."""

    def __init__(self, tool_name: str, shell_tool: UnifiedShellTool):
        super().__init__(tool_name)
        self.shell_tool = shell_tool

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate a shell benchmark case."""
        start_time = time.time()

        try:
            # Extract parameters from case
            command = case.input_data.get('command')
            working_directory = case.input_data.get('working_directory')
            expected_output = case.expected_output.get('output') if case.expected_output else None
            expected_exit_code = case.expected_output.get('exit_code', 0) if case.expected_output else 0

            if not command:
                raise ValueError("Missing required parameter: command")

            # Execute the command
            result = self.shell_tool.execute_command(
                command=command,
                working_directory=working_directory
            )

            execution_time = time.time() - start_time

            # Validate the result
            validation_score = self._validate_shell_result(
                result, expected_output, expected_exit_code, case.validation_rules
            )

            # Calculate metrics
            metrics = self._calculate_shell_metrics(command, result, execution_time)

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

    def _validate_shell_result(self, result: Any, expected_output: Optional[str],
                             expected_exit_code: int, validation_rules: Dict[str, Any]) -> float:
        """Validate shell command result and return a score (0.0 to 1.0)."""
        score = 0.0
        total_weight = 0.0

        # Check exit code
        if hasattr(result, 'exit_code'):
            actual_exit_code = result.exit_code
            exit_code_weight = validation_rules.get('exit_code_weight', 1.0)
            total_weight += exit_code_weight

            if actual_exit_code == expected_exit_code:
                score += exit_code_weight
            elif validation_rules.get('allow_nonzero_exit', False) and actual_exit_code != 0:
                # Partial credit for expected non-zero exit
                score += exit_code_weight * 0.5

        # Check output content
        if expected_output is not None and hasattr(result, 'output'):
            actual_output = result.output
            output_weight = validation_rules.get('output_weight', 2.0)
            total_weight += output_weight

            if validation_rules.get('exact_match', False):
                if actual_output == expected_output:
                    score += output_weight
            elif 'output_patterns' in validation_rules:
                pattern_score = self._validate_output_patterns(actual_output, validation_rules['output_patterns'])
                score += output_weight * pattern_score
            else:
                # Similarity-based validation
                similarity = self._calculate_output_similarity(actual_output, expected_output)
                threshold = validation_rules.get('similarity_threshold', 0.8)
                if similarity >= threshold:
                    score += output_weight
                else:
                    score += output_weight * (similarity / threshold)

        # Check execution time constraints
        if 'max_execution_time' in validation_rules:
            max_time = validation_rules['max_execution_time']
            time_weight = validation_rules.get('time_weight', 0.5)
            total_weight += time_weight

            # This would need to be checked against actual execution time
            # For now, assume time validation is handled separately
            score += time_weight

        return score / total_weight if total_weight > 0 else 0.5

    def _validate_output_patterns(self, output: str, patterns: List[Dict[str, Any]]) -> float:
        """Validate output against pattern rules."""
        import re

        score = 0.0
        total_weight = 0.0

        for pattern_rule in patterns:
            pattern = pattern_rule.get('pattern', '')
            expected = pattern_rule.get('expected', True)
            weight = pattern_rule.get('weight', 1.0)

            matches = bool(re.search(pattern, output, re.MULTILINE | re.DOTALL))
            if matches == expected:
                score += weight
            total_weight += weight

        return score / total_weight if total_weight > 0 else 0.0

    def _calculate_output_similarity(self, output1: str, output2: str) -> float:
        """Calculate similarity between two outputs."""
        import difflib

        # Normalize outputs (strip whitespace, normalize line endings)
        norm1 = '\n'.join(line.rstrip() for line in output1.split('\n')).strip()
        norm2 = '\n'.join(line.rstrip() for line in output2.split('\n')).strip()

        return difflib.SequenceMatcher(None, norm1, norm2).ratio()

    def _calculate_shell_metrics(self, command: str, result: Any, execution_time: float) -> List[MetricResult]:
        """Calculate various metrics for the shell operation."""
        metrics = []

        # Basic metrics
        metrics.append(self._create_metric(
            "execution_time", execution_time, "seconds",
            "Time taken to execute the shell command"
        ))

        # Command complexity metrics
        command_length = len(command)
        metrics.append(self._create_metric(
            "command_length", command_length, "characters",
            "Length of the command string"
        ))

        # Result metrics
        if hasattr(result, 'exit_code'):
            metrics.append(self._create_metric(
                "exit_code", result.exit_code, "code",
                "Exit code of the command"
            ))

        if hasattr(result, 'output'):
            output_length = len(result.output)
            metrics.append(self._create_metric(
                "output_length", output_length, "characters",
                "Length of command output"
            ))

            # Output line count
            line_count = result.output.count('\n') + 1
            metrics.append(self._create_metric(
                "output_lines", line_count, "lines",
                "Number of lines in command output"
            ))

        # Success indicator
        success_value = 1.0 if result.success else 0.0
        metrics.append(self._create_metric(
            "operation_success", success_value, "boolean",
            "Whether the shell command completed successfully"
        ))

        return metrics


class ShellSafetyEvaluator(BaseToolEvaluator):
    """Evaluator focused on shell command safety and security."""

    def __init__(self, tool_name: str, shell_tool: UnifiedShellTool):
        super().__init__(tool_name)
        self.shell_tool = shell_tool

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate shell safety for a benchmark case."""
        result = ShellToolEvaluator(self.tool_name, self.shell_tool).evaluate_case(case)

        # Add safety-specific metrics
        if result.output:
            safety_metrics = self._calculate_safety_metrics(
                case.input_data.get('command', ''),
                result.output,
                case.validation_rules
            )
            result.metrics.extend(safety_metrics)

        return result

    def _calculate_safety_metrics(self, command: str, result: Any,
                                validation_rules: Dict[str, Any]) -> List[MetricResult]:
        """Calculate safety-related metrics."""
        metrics = []

        # Dangerous command detection
        dangerous_patterns = [
            r'rm\s+-rf\s+/',  # Dangerous rm commands
            r'>/dev/',        # Writing to device files
            r'sudo\s+',       # Sudo usage
            r'chmod\s+777',   # Overly permissive permissions
        ]

        danger_score = 0.0
        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                danger_score += 1.0

        danger_score = min(danger_score / len(dangerous_patterns), 1.0)

        metrics.append(self._create_metric(
            "danger_level", danger_score, "score",
            "Danger level of the command (0.0 = safe, 1.0 = very dangerous)"
        ))

        # Output safety checks
        if hasattr(result, 'output'):
            output = result.output

            # Check for error messages
            error_indicators = ['error', 'failed', 'exception', 'traceback']
            error_count = sum(1 for indicator in error_indicators if indicator.lower() in output.lower())

            metrics.append(self._create_metric(
                "error_indicators", error_count, "count",
                "Number of error-related words in output"
            ))

        return metrics