"""
Tests for the Health Monitor module.
"""

import pytest
import tempfile
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.database import Database
from src.core.health_monitor import HealthMonitor, HealthStatus


@pytest.fixture
def health_system():
    """Create database and health monitor for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        db = Database(db_path)
        monitor = HealthMonitor(db, check_interval=1)
        yield db, monitor
        db.close_connection()


class TestHealthMonitor:
    def test_health_check(self, health_system):
        """Test health check execution."""
        db, monitor = health_system
        report = monitor.perform_health_check()
        
        assert report.status in [HealthStatus.HEALTHY, HealthStatus.DEGRADED, HealthStatus.CRITICAL]
        assert len(report.checks) > 0

    def test_connection_check(self, health_system):
        """Test connection health check."""
        db, monitor = health_system
        report = monitor.perform_health_check()
        
        conn_check = next((c for c in report.checks if c.check_name == "connection"), None)
        assert conn_check is not None
        assert conn_check.passed is True

    def test_integrity_check(self, health_system):
        """Test integrity health check."""
        db, monitor = health_system
        report = monitor.perform_health_check()
        
        integrity_check = next((c for c in report.checks if c.check_name == "integrity"), None)
        assert integrity_check is not None
        assert integrity_check.passed is True

    def test_health_summary(self, health_system):
        """Test health summary generation."""
        db, monitor = health_system
        monitor.perform_health_check()
        
        summary = monitor.get_summary()
        assert "status" in summary
        assert "is_running" in summary

    def test_monitor_start_stop(self, health_system):
        """Test monitor start and stop."""
        db, monitor = health_system
        
        monitor.start()
        assert monitor._running is True
        
        time.sleep(0.5)
        
        monitor.stop()
        assert monitor._running is False
