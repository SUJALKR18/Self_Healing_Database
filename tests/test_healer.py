"""
Tests for the Healer module.
"""

import pytest
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.database import Database
from src.core.health_monitor import HealthMonitor
from src.core.backup_manager import BackupManager
from src.core.recovery_engine import RecoveryEngine
from src.core.self_optimizer import SelfOptimizer
from src.healing.healer import Healer, HealingAction


@pytest.fixture
def healer_system():
    """Create complete healing system for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        db_path = tmpdir / "test.db"
        backup_dir = tmpdir / "backups"
        
        db = Database(db_path)
        health = HealthMonitor(db, check_interval=1)
        backup = BackupManager(db, backup_dir)
        recovery = RecoveryEngine(db, backup)
        optimizer = SelfOptimizer(db)
        healer = Healer(db, health, backup, recovery, optimizer, enabled=True)
        
        yield db, health, backup, recovery, optimizer, healer
        db.close_connection()


class TestHealer:
    def test_manual_vacuum(self, healer_system):
        """Test manual VACUUM healing action."""
        db, health, backup, recovery, optimizer, healer = healer_system
        
        event = healer.manual_heal(HealingAction.RUN_VACUUM)
        assert event.success is True
        assert event.action == HealingAction.RUN_VACUUM

    def test_manual_analyze(self, healer_system):
        """Test manual ANALYZE healing action."""
        db, health, backup, recovery, optimizer, healer = healer_system
        
        event = healer.manual_heal(HealingAction.RUN_ANALYZE)
        assert event.success is True

    def test_manual_backup(self, healer_system):
        """Test manual backup creation."""
        db, health, backup, recovery, optimizer, healer = healer_system
        
        event = healer.manual_heal(HealingAction.CREATE_BACKUP)
        assert event.success is True

    def test_healing_stats(self, healer_system):
        """Test healing statistics."""
        db, health, backup, recovery, optimizer, healer = healer_system
        
        healer.manual_heal(HealingAction.RUN_ANALYZE)
        
        stats = healer.get_healing_stats()
        assert stats["total_actions"] >= 1
        assert stats["enabled"] is True

    def test_healing_history(self, healer_system):
        """Test healing history tracking."""
        db, health, backup, recovery, optimizer, healer = healer_system
        
        healer.manual_heal(HealingAction.RUN_VACUUM)
        healer.manual_heal(HealingAction.RUN_ANALYZE)
        
        history = healer.get_healing_history()
        assert len(history) >= 2
