"""
Self-Healing Database - Diagnostics Module
Root cause analysis and issue classification.
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class IssueType(Enum):
    CONNECTION = "connection"
    CORRUPTION = "corruption"
    PERFORMANCE = "performance"
    DISK_SPACE = "disk_space"
    UNKNOWN = "unknown"


class IssueSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class DiagnosticResult:
    issue_type: IssueType
    severity: IssueSeverity
    description: str
    root_cause: str
    recommendations: List[str]
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class Diagnostics:
    def __init__(self, database, health_monitor):
        self.database = database
        self.health_monitor = health_monitor
        self._diagnostic_history: List[DiagnosticResult] = []
        logger.info("Diagnostics initialized")

    def run_diagnostics(self) -> DiagnosticResult:
        health_report = self.health_monitor.get_last_report()
        if not health_report:
            return DiagnosticResult(IssueType.UNKNOWN, IssueSeverity.LOW, 
                                   "No health data", "Health monitoring not active", ["Start health monitor"])
        
        issues = []
        for check in health_report.checks:
            if not check.passed:
                issues.append(check)
        
        if not issues:
            return DiagnosticResult(IssueType.UNKNOWN, IssueSeverity.LOW,
                                   "No issues detected", "System is healthy", [])
        
        result = self._analyze_issues(issues)
        self._diagnostic_history.append(result)
        return result

    def _analyze_issues(self, failed_checks) -> DiagnosticResult:
        check_names = [c.check_name for c in failed_checks]
        
        if "connection" in check_names:
            return DiagnosticResult(
                IssueType.CONNECTION, IssueSeverity.CRITICAL,
                "Database connection failure", "Connection to database lost or blocked",
                ["Reset connection pool", "Check database file exists", "Check file permissions"]
            )
        
        if "integrity" in check_names:
            return DiagnosticResult(
                IssueType.CORRUPTION, IssueSeverity.CRITICAL,
                "Database corruption detected", "Database file is corrupted",
                ["Restore from backup", "Run integrity repair", "Check disk health"]
            )
        
        if "disk_space" in check_names:
            return DiagnosticResult(
                IssueType.DISK_SPACE, IssueSeverity.HIGH,
                "Disk space running low", "Insufficient disk space for operations",
                ["Run VACUUM to reclaim space", "Archive old data", "Free disk space"]
            )
        
        if "query_latency" in check_names or "error_rate" in check_names:
            return DiagnosticResult(
                IssueType.PERFORMANCE, IssueSeverity.MEDIUM,
                "Performance degradation", "Queries running slower than expected",
                ["Run ANALYZE", "Check for missing indexes", "Review slow queries"]
            )
        
        return DiagnosticResult(
            IssueType.UNKNOWN, IssueSeverity.LOW,
            "Unknown issue", "Could not determine root cause",
            ["Review logs", "Run manual diagnostics"]
        )

    def get_system_info(self) -> Dict[str, Any]:
        db_metrics = self.database.get_metrics()
        health_summary = self.health_monitor.get_summary()
        return {
            "database": db_metrics,
            "health": health_summary,
            "timestamp": datetime.now().isoformat()
        }

    def generate_report(self) -> Dict[str, Any]:
        diagnostic = self.run_diagnostics()
        return {
            "issue_type": diagnostic.issue_type.value,
            "severity": diagnostic.severity.value,
            "description": diagnostic.description,
            "root_cause": diagnostic.root_cause,
            "recommendations": diagnostic.recommendations,
            "system_info": self.get_system_info(),
            "timestamp": diagnostic.timestamp.isoformat()
        }

    def get_diagnostic_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        return [{
            "issue_type": d.issue_type.value, "severity": d.severity.value,
            "description": d.description, "timestamp": d.timestamp.isoformat()
        } for d in self._diagnostic_history[-limit:]]
