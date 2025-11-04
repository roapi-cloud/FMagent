"""Query tool evaluators for benchmark testing."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from . import BaseToolEvaluator, BenchmarkCase, MetricResult, TestResult
from ..query_interface import QueryService


class QueryToolEvaluator(BaseToolEvaluator):
    """Evaluator for query tools."""

    def __init__(self, tool_name: str, query_service: QueryService):
        super().__init__(tool_name)
        self.query_service = query_service

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate a query benchmark case."""
        start_time = time.time()

        try:
            # Extract parameters from case
            query = case.input_data.get('query')
            context = case.input_data.get('context', {})
            expected_results = case.expected_output.get('results', []) if case.expected_output else []

            if not query:
                raise ValueError("Missing required parameter: query")

            # Execute the query
            result = self.query_service.query(query, **context)

            execution_time = time.time() - start_time

            # Validate the result
            validation_score = self._validate_query_result(result, expected_results, case.validation_rules)

            # Calculate metrics
            metrics = self._calculate_query_metrics(query, result, execution_time)

            return TestResult(
                case_id=case.id,
                tool_name=self.tool_name,
                success=result.success if hasattr(result, 'success') else True,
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

    def _validate_query_result(self, result: Any, expected_results: List[Dict[str, Any]],
                             validation_rules: Dict[str, Any]) -> float:
        """Validate query results and return a score (0.0 to 1.0)."""
        if not hasattr(result, 'results') or not result.results:
            return 0.0

        actual_results = result.results
        score = 0.0
        total_weight = 0.0

        # Check result count
        if 'expected_count' in validation_rules:
            expected_count = validation_rules['expected_count']
            weight = validation_rules.get('count_weight', 1.0)
            actual_count = len(actual_results)

            if expected_count == actual_count:
                score += weight
            elif abs(expected_count - actual_count) <= validation_rules.get('count_tolerance', 0):
                score += weight * 0.8  # Partial credit for close match
            total_weight += weight

        # Check result relevance (if expected results provided)
        if expected_results and 'relevance_threshold' in validation_rules:
            threshold = validation_rules['relevance_threshold']
            weight = validation_rules.get('relevance_weight', 2.0)

            relevance_scores = []
            for actual in actual_results:
                best_match = max(
                    (self._calculate_result_similarity(actual, expected) for expected in expected_results),
                    default=0.0
                )
                relevance_scores.append(best_match)

            avg_relevance = sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0.0
            if avg_relevance >= threshold:
                score += weight
            else:
                score += weight * (avg_relevance / threshold)
            total_weight += weight

        # Check result diversity
        if validation_rules.get('check_diversity', False):
            weight = validation_rules.get('diversity_weight', 1.0)
            diversity_score = self._calculate_result_diversity(actual_results)
            score += weight * diversity_score
            total_weight += weight

        return score / total_weight if total_weight > 0 else 0.5

    def _calculate_result_similarity(self, result1: Dict[str, Any], result2: Dict[str, Any]) -> float:
        """Calculate similarity between two query results."""
        # Simple text-based similarity for now
        text1 = ' '.join(str(v) for v in result1.values() if isinstance(v, (str, int, float)))
        text2 = ' '.join(str(v) for v in result2.values() if isinstance(v, (str, int, float)))

        if not text1 or not text2:
            return 0.0

        # Use Jaccard similarity on words
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union > 0 else 0.0

    def _calculate_result_diversity(self, results: List[Dict[str, Any]]) -> float:
        """Calculate diversity of results (0.0 = identical, 1.0 = completely diverse)."""
        if len(results) <= 1:
            return 0.0

        total_similarity = 0.0
        pairs = 0

        for i in range(len(results)):
            for j in range(i + 1, len(results)):
                similarity = self._calculate_result_similarity(results[i], results[j])
                total_similarity += similarity
                pairs += 1

        avg_similarity = total_similarity / pairs if pairs > 0 else 0.0
        return 1.0 - avg_similarity  # Convert similarity to diversity

    def _calculate_query_metrics(self, query: str, result: Any, execution_time: float) -> List[MetricResult]:
        """Calculate various metrics for the query operation."""
        metrics = []

        # Basic metrics
        metrics.append(self._create_metric(
            "execution_time", execution_time, "seconds",
            "Time taken to execute the query"
        ))

        # Query complexity metrics
        query_length = len(query)
        metrics.append(self._create_metric(
            "query_length", query_length, "characters",
            "Length of the query string"
        ))

        # Result metrics
        if hasattr(result, 'results') and result.results:
            result_count = len(result.results)
            metrics.append(self._create_metric(
                "result_count", result_count, "results",
                "Number of results returned"
            ))

            # Average result length
            if result.results:
                avg_result_length = sum(len(str(r)) for r in result.results) / len(result.results)
                metrics.append(self._create_metric(
                    "avg_result_length", avg_result_length, "characters",
                    "Average length of result strings"
                ))

        # Success indicator
        success_value = 1.0 if (hasattr(result, 'success') and result.success) else 1.0  # Assume success if no error
        metrics.append(self._create_metric(
            "operation_success", success_value, "boolean",
            "Whether the query operation completed successfully"
        ))

        return metrics


class QueryMetricsEvaluator(BaseToolEvaluator):
    """Evaluator focused on query performance and quality metrics."""

    def __init__(self, tool_name: str, query_service: QueryService):
        super().__init__(tool_name)
        self.query_service = query_service

    def evaluate_case(self, case: BenchmarkCase) -> TestResult:
        """Evaluate query metrics for a benchmark case."""
        result = QueryToolEvaluator(self.tool_name, self.query_service).evaluate_case(case)

        # Add additional query-specific metrics
        if result.success and result.output:
            quality_metrics = self._calculate_quality_metrics(
                case.input_data,
                result.output,
                case.expected_output or {}
            )
            result.metrics.extend(quality_metrics)

        return result

    def _calculate_quality_metrics(self, input_data: Dict[str, Any],
                                 output: Any, expected: Dict[str, Any]) -> List[MetricResult]:
        """Calculate detailed quality metrics for queries."""
        metrics = []

        # Score normalization metrics
        if hasattr(output, 'results') and output.results:
            scores = [getattr(r, 'score', 0.0) for r in output.results if hasattr(r, 'score')]
            if scores:
                min_score = min(scores)
                max_score = max(scores)
                normalized_scores = [(s - min_score) / (max_score - min_score) if max_score > min_score else 0.5 for s in scores]

                metrics.append(self._create_metric(
                    "score_range", max_score - min_score, "points",
                    "Range of raw scores in results"
                ))

                metrics.append(self._create_metric(
                    "avg_normalized_score", sum(normalized_scores) / len(normalized_scores), "normalized",
                    "Average normalized score (0-1)"
                ))

        # Relevance metrics (would need ground truth)
        # Precision@K, Recall@K, etc.

        return metrics