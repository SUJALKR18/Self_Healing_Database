"""
Self-Healing Database - Health Monitor Module
Continuous health checks, metrics collection, and anomaly detection.
"""

import time
import psutil
import logging
import threading
from enum import Enum
from pathlib import Path
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Database health status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a single health check."""
    check_name: str
    passed: bool
    message: str
    value: Optional[Any] = None
    threshold: Optional[Any] = None
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class HealthReport:
    """Complete health report."""
    status: HealthStatus
    checks: List[HealthCheckResult]
    timestamp: datetime
    issues: List[str]
    recommendations: List[str]


class HealthMonitor:
    """
    Database health monitoring system with:
    - Continuous health checks
    - Metrics collection
    - Anomaly detection
    - Alert generation
    """

    def __init__(
        self,
        database,
        check_interval: int = 10,
        max_query_latency_ms: float = 1000,
        disk_warning_percent: float = 80,
        disk_critical_percent: float = 95
    ):
        self.database = database
        self.check_interval = check_interval
        self.max_query_latency_ms = max_query_latency_ms
        self.disk_warning_percent = disk_warning_percent
        self.disk_critical_percent = disk_critical_percent
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        
        # Metrics history (keep last 1000 readings)
        self._metrics_history: deque = deque(maxlen=1000)
        self._health_history: deque = deque(maxlen=100)
        
        # Current status
        self._current_status = HealthStatus.UNKNOWN
        self._last_check_time: Optional[datetime] = None
        self._last_report: Optional[HealthReport] = None
        
        # Callbacks for alerts
        self._alert_callbacks: List[Callable] = []
        
        logger.info("Health monitor initialized")

    def start(self) -> None:
        """Start the health monitoring thread."""
        if self._running:
            logger.warning("Health monitor already running")
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("Health monitor started")

    def stop(self) -> None:
        """Stop the health monitoring thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Health monitor stopped")

    def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        while self._running:
            try:
                report = self.perform_health_check()
                self._process_report(report)
            except Exception as e:
                logger.error(f"Health check error: {e}")
            
            time.sleep(self.check_interval)

    def perform_health_check(self) -> HealthReport:
        """Perform a complete health check."""
        checks = []
        issues = []
        recommendations = []
        
        # 1. Connection check
        conn_check = self._check_connection()
        checks.append(conn_check)
        if not conn_check.passed:
            issues.append("Database connection failed")
            recommendations.append("Check database file accessibility")
        
        # 2. Integrity check
        integrity_check = self._check_integrity()
        checks.append(integrity_check)
        if not integrity_check.passed:
            issues.append("Database integrity check failed")
            recommendations.append("Restore from backup or run repair")
        
        # 3. Query latency check
        latency_check = self._check_query_latency()
        checks.append(latency_check)
        if not latency_check.passed:
            issues.append(f"High query latency: {latency_check.value}ms")
            recommendations.append("Run VACUUM and ANALYZE to optimize")
        
        # 4. Disk space check
        disk_check = self._check_disk_space()
        checks.append(disk_check)
        if not disk_check.passed:
            issues.append(f"Disk usage high: {disk_check.value}%")
            recommendations.append("Free up disk space or archive old data")
        
        # 5. Error rate check
        error_check = self._check_error_rate()
        checks.append(error_check)
        if not error_check.passed:
            issues.append(f"High error rate: {error_check.value}%")
            recommendations.append("Review recent queries and fix errors")
        
        # Determine overall status
        failed_checks = [c for c in checks if not c.passed]
        
        if len(failed_checks) == 0:
            status = HealthStatus.HEALTHY
        elif len(failed_checks) <= 2:
            status = HealthStatus.DEGRADED
        else:
            status = HealthStatus.CRITICAL
        
        # Mark critical if connection or integrity fails
        if not conn_check.passed or not integrity_check.passed:
            status = HealthStatus.CRITICAL
        
        report = HealthReport(
            status=status,
            checks=checks,
            timestamp=datetime.now(),
            issues=issues,
            recommendations=recommendations
        )
        
        self._last_report = report
        self._last_check_time = datetime.now()
        self._current_status = status
        
        return report

    def _check_connection(self) -> HealthCheckResult:
        """Check if database connection is working."""
        try:
            result = self.database.execute("SELECT 1 as test")
            passed = result.success and result.data and result.data[0].get('test') == 1
            return HealthCheckResult(
                check_name="connection",
                passed=passed,
                message="Connection OK" if passed else "Connection failed",
                value=result.execution_time_ms
            )
        except Exception as e:
            return HealthCheckResult(
                check_name="connection",
                passed=False,
                message=f"Connection error: {str(e)}"
            )

    def _check_integrity(self) -> HealthCheckResult:
        """Check database integrity."""
        try:
            is_valid, message = self.database.check_integrity()
            return HealthCheckResult(
                check_name="integrity",
                passed=is_valid,
                message=message,
                value=message
            )
        except Exception as e:
            return HealthCheckResult(
                check_name="integrity",
                passed=False,
                message=f"Integrity check error: {str(e)}"
            )

    def _check_query_latency(self) -> HealthCheckResult:
        """Check average query latency."""
        metrics = self.database.get_metrics()
        avg_latency = metrics.get('avg_query_time_ms', 0)
        passed = avg_latency < self.max_query_latency_ms
        
        return HealthCheckResult(
            check_name="query_latency",
            passed=passed,
            message=f"Avg latency: {avg_latency:.2f}ms",
            value=round(avg_latency, 2),
            threshold=self.max_query_latency_ms
        )

    def _check_disk_space(self) -> HealthCheckResult:
        """Check disk space usage."""
        try:
            db_path = Path(self.database.db_path)
            disk_usage = psutil.disk_usage(str(db_path.parent))
            usage_percent = disk_usage.percent
            
            passed = usage_percent < self.disk_warning_percent
            status = "OK"
            if usage_percent >= self.disk_critical_percent:
                status = "CRITICAL"
            elif usage_percent >= self.disk_warning_percent:
                status = "WARNING"
            
            return HealthCheckResult(
                check_name="disk_space",
                passed=passed,
                message=f"Disk usage: {usage_percent:.1f}% ({status})",
                value=round(usage_percent, 1),
                threshold=self.disk_warning_percent
            )
        except Exception as e:
            return HealthCheckResult(
                check_name="disk_space",
                passed=True,  # Don't fail if we can't check
                message=f"Could not check disk: {str(e)}"
            )

    def _check_error_rate(self) -> HealthCheckResult:
        """Check query error rate."""
        metrics = self.database.get_metrics()
        total = metrics.get('total_queries', 0)
        failed = metrics.get('failed_queries', 0)
        
        if total == 0:
            error_rate = 0
        else:
            error_rate = (failed / total) * 100
        
        passed = error_rate < 5  # Less than 5% error rate
        
        return HealthCheckResult(
            check_name="error_rate",
            passed=passed,
            message=f"Error rate: {error_rate:.2f}%",
            value=round(error_rate, 2),
            threshold=5.0
        )

    def _process_report(self, report: HealthReport) -> None:
        """Process health report and trigger alerts if needed."""
        with self._lock:
            self._health_history.append(report)
            
            # Collect metrics
            metrics = self._collect_metrics()
            self._metrics_history.append(metrics)
        
        # Trigger alerts if status changed
        if len(self._health_history) >= 2:
            prev_status = self._health_history[-2].status
            if report.status != prev_status:
                self._trigger_alerts(report, prev_status)
        
        # Log status
        if report.status == HealthStatus.CRITICAL:
            logger.critical(f"Database health CRITICAL: {report.issues}")
        elif report.status == HealthStatus.DEGRADED:
            logger.warning(f"Database health DEGRADED: {report.issues}")
        else:
            logger.debug(f"Database health: {report.status.value}")

    def _collect_metrics(self) -> Dict[str, Any]:
        """Collect current metrics."""
        db_metrics = self.database.get_metrics()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "status": self._current_status.value,
            **db_metrics
        }

    def _trigger_alerts(self, report: HealthReport, prev_status: HealthStatus) -> None:
        """Trigger alert callbacks on status change."""
        for callback in self._alert_callbacks:
            try:
                callback(report, prev_status)
            except Exception as e:
                logger.error(f"Alert callback error: {e}")

    def add_alert_callback(self, callback: Callable) -> None:
        """Add a callback function for alerts."""
        self._alert_callbacks.append(callback)

    def get_current_status(self) -> HealthStatus:
        """Get current health status."""
        return self._current_status

    def get_last_report(self) -> Optional[HealthReport]:
        """Get the last health report."""
        return self._last_report

    def get_metrics_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent metrics history."""
        with self._lock:
            history = list(self._metrics_history)
            return history[-limit:] if len(history) > limit else history

    def get_health_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent health check history."""
        with self._lock:
            history = []
            for report in list(self._health_history)[-limit:]:
                history.append({
                    "status": report.status.value,
                    "timestamp": report.timestamp.isoformat(),
                    "issues": report.issues,
                    "checks_passed": sum(1 for c in report.checks if c.passed),
                    "checks_total": len(report.checks)
                })
            return history

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the health monitor state."""
        return {
            "status": self._current_status.value,
            "last_check": self._last_check_time.isoformat() if self._last_check_time else None,
            "is_running": self._running,
            "check_interval_seconds": self.check_interval,
            "issues": self._last_report.issues if self._last_report else [],
            "recommendations": self._last_report.recommendations if self._last_report else [],
            "metrics_count": len(self._metrics_history),
            "health_checks_count": len(self._health_history)
        }
