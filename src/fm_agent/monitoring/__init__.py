"""Tool monitoring system for FM Agent - tracks success rates, latency, and health signals."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum


class ToolCallStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class ToolCallRecord:
    """Record of a single tool call."""
    tool_name: str
    operation: str
    status: ToolCallStatus
    start_time: float
    end_time: float
    latency: float = field(init=False)
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.latency = self.end_time - self.start_time


@dataclass
class ToolMetrics:
    """Aggregated metrics for a tool."""
    tool_name: str
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    timeout_calls: int = 0
    cancelled_calls: int = 0

    # Latency metrics (in seconds)
    avg_latency: float = 0.0
    min_latency: float = float('inf')
    max_latency: float = 0.0
    p95_latency: float = 0.0
    p99_latency: float = 0.0

    # Success rate metrics
    success_rate: float = 0.0
    error_rate: float = 0.0

    # Health status
    health_status: HealthStatus = HealthStatus.UNKNOWN
    last_updated: float = field(default_factory=time.time)

    def update(self, record: ToolCallRecord) -> None:
        """Update metrics with a new call record."""
        self.total_calls += 1
        self.last_updated = time.time()

        if record.status == ToolCallStatus.SUCCESS:
            self.successful_calls += 1
        elif record.status == ToolCallStatus.ERROR:
            self.failed_calls += 1
        elif record.status == ToolCallStatus.TIMEOUT:
            self.timeout_calls += 1
        elif record.status == ToolCallStatus.CANCELLED:
            self.cancelled_calls += 1

        # Update latency metrics
        self.avg_latency = ((self.avg_latency * (self.total_calls - 1)) + record.latency) / self.total_calls
        self.min_latency = min(self.min_latency, record.latency)
        self.max_latency = max(self.max_latency, record.latency)

        # Update rates
        self.success_rate = self.successful_calls / self.total_calls
        self.error_rate = (self.failed_calls + self.timeout_calls) / self.total_calls

        # Update health status
        self._update_health_status()

    def _update_health_status(self) -> None:
        """Update health status based on current metrics."""
        if self.total_calls < 10:
            self.health_status = HealthStatus.UNKNOWN
            return

        # Health criteria
        success_rate_threshold = 0.8  # 80% success rate
        latency_threshold = 30.0      # 30 seconds max latency
        error_rate_threshold = 0.2    # 20% error rate

        if self.success_rate >= success_rate_threshold and self.avg_latency <= latency_threshold:
            self.health_status = HealthStatus.HEALTHY
        elif self.success_rate >= 0.5 or self.error_rate <= error_rate_threshold:
            self.health_status = HealthStatus.DEGRADED
        else:
            self.health_status = HealthStatus.UNHEALTHY


@dataclass
class MonitoringConfig:
    """Configuration for the monitoring system."""
    max_records: int = 10000  # Maximum records to keep in memory
    health_check_interval: int = 60  # Health check interval in seconds
    alert_thresholds: Dict[str, float] = field(default_factory=lambda: {
        'success_rate': 0.8,
        'max_latency': 30.0,
        'error_rate': 0.2,
    })


class ToolMonitor:
    """Monitors tool performance and health."""

    def __init__(self, config: Optional[MonitoringConfig] = None):
        self.config = config or MonitoringConfig()
        self.records: deque[ToolCallRecord] = deque(maxlen=self.config.max_records)
        self.metrics: Dict[str, ToolMetrics] = {}
        self.alerts: List[Dict[str, Any]] = []
        self._lock = threading.Lock()

        # Start health check thread
        self._health_check_thread = threading.Thread(
            target=self._health_check_loop,
            daemon=True
        )
        self._health_check_thread.start()

    def record_call(self, tool_name: str, operation: str, status: ToolCallStatus,
                   start_time: float, end_time: float, error_message: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> None:
        """Record a tool call."""
        record = ToolCallRecord(
            tool_name=tool_name,
            operation=operation,
            status=status,
            start_time=start_time,
            end_time=end_time,
            error_message=error_message,
            metadata=metadata or {}
        )

        with self._lock:
            self.records.append(record)

            # Update metrics
            if tool_name not in self.metrics:
                self.metrics[tool_name] = ToolMetrics(tool_name=tool_name)
            self.metrics[tool_name].update(record)

            # Check for alerts
            self._check_alerts(tool_name, record)

    def get_metrics(self, tool_name: Optional[str] = None) -> Dict[str, ToolMetrics]:
        """Get metrics for tools."""
        with self._lock:
            if tool_name:
                return {tool_name: self.metrics.get(tool_name, ToolMetrics(tool_name=tool_name))}
            return self.metrics.copy()

    def get_recent_records(self, tool_name: Optional[str] = None, limit: int = 100) -> List[ToolCallRecord]:
        """Get recent call records."""
        with self._lock:
            records = list(self.records)
            if tool_name:
                records = [r for r in records if r.tool_name == tool_name]
            return records[-limit:]

    def get_health_status(self) -> Dict[str, HealthStatus]:
        """Get health status for all tools."""
        with self._lock:
            return {name: metrics.health_status for name, metrics in self.metrics.items()}

    def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent alerts."""
        with self._lock:
            return self.alerts[-limit:]

    def _check_alerts(self, tool_name: str, record: ToolCallRecord) -> None:
        """Check for alert conditions."""
        metrics = self.metrics[tool_name]
        thresholds = self.config.alert_thresholds

        alerts = []

        # Success rate alert
        if metrics.success_rate < thresholds['success_rate'] and metrics.total_calls >= 10:
            alerts.append({
                'type': 'success_rate',
                'tool_name': tool_name,
                'severity': 'warning',
                'message': f"Success rate dropped below {thresholds['success_rate']:.1%}",
                'value': metrics.success_rate,
                'threshold': thresholds['success_rate'],
                'timestamp': time.time(),
            })

        # Latency alert
        if record.latency > thresholds['max_latency']:
            alerts.append({
                'type': 'latency',
                'tool_name': tool_name,
                'severity': 'warning',
                'message': f"Call latency exceeded {thresholds['max_latency']}s",
                'value': record.latency,
                'threshold': thresholds['max_latency'],
                'timestamp': time.time(),
            })

        # Error rate alert
        if metrics.error_rate > thresholds['error_rate'] and metrics.total_calls >= 10:
            alerts.append({
                'type': 'error_rate',
                'tool_name': tool_name,
                'severity': 'error',
                'message': f"Error rate exceeded {thresholds['error_rate']:.1%}",
                'value': metrics.error_rate,
                'threshold': thresholds['error_rate'],
                'timestamp': time.time(),
            })

        self.alerts.extend(alerts)

        # Keep only recent alerts
        max_alerts = 1000
        if len(self.alerts) > max_alerts:
            self.alerts = self.alerts[-max_alerts:]

    def _health_check_loop(self) -> None:
        """Periodic health check loop."""
        while True:
            time.sleep(self.config.health_check_interval)

            with self._lock:
                current_time = time.time()

                # Update health status for all tools
                for metrics in self.metrics.values():
                    # Mark as stale if no updates in 5x health check interval
                    if current_time - metrics.last_updated > (self.config.health_check_interval * 5):
                        metrics.health_status = HealthStatus.UNKNOWN
                    else:
                        metrics._update_health_status()

    def get_summary_report(self) -> Dict[str, Any]:
        """Generate a summary report of monitoring data."""
        with self._lock:
            total_calls = sum(m.total_calls for m in self.metrics.values())
            healthy_tools = sum(1 for m in self.metrics.values() if m.health_status == HealthStatus.HEALTHY)
            degraded_tools = sum(1 for m in self.metrics.values() if m.health_status == HealthStatus.DEGRADED)
            unhealthy_tools = sum(1 for m in self.metrics.values() if m.health_status == HealthStatus.UNHEALTHY)

            return {
                'timestamp': time.time(),
                'total_tools': len(self.metrics),
                'total_calls': total_calls,
                'healthy_tools': healthy_tools,
                'degraded_tools': degraded_tools,
                'unhealthy_tools': unhealthy_tools,
                'active_alerts': len([a for a in self.alerts if time.time() - a['timestamp'] < 3600]),  # Last hour
                'tool_metrics': {
                    name: {
                        'total_calls': m.total_calls,
                        'success_rate': m.success_rate,
                        'avg_latency': m.avg_latency,
                        'health_status': m.health_status.value,
                    }
                    for name, m in self.metrics.items()
                }
            }


class MonitoringContext:
    """Context manager for monitoring tool calls."""

    def __init__(self, monitor: ToolMonitor, tool_name: str, operation: str):
        self.monitor = monitor
        self.tool_name = tool_name
        self.operation = operation
        self.start_time = time.time()
        self.status = ToolCallStatus.SUCCESS
        self.error_message = None
        self.metadata = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = time.time()

        if exc_type is not None:
            self.status = ToolCallStatus.ERROR
            self.error_message = str(exc_val)
        elif hasattr(self, '_timeout') and self._timeout:
            self.status = ToolCallStatus.TIMEOUT
        elif hasattr(self, '_cancelled') and self._cancelled:
            self.status = ToolCallStatus.CANCELLED

        self.monitor.record_call(
            tool_name=self.tool_name,
            operation=self.operation,
            status=self.status,
            start_time=self.start_time,
            end_time=end_time,
            error_message=self.error_message,
            metadata=self.metadata
        )

    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata for this call."""
        self.metadata[key] = value

    def mark_timeout(self) -> None:
        """Mark this call as timed out."""
        self._timeout = True

    def mark_cancelled(self) -> None:
        """Mark this call as cancelled."""
        self._cancelled = True