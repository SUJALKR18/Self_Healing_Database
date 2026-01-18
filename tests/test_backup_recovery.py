"""
Tests for Backup and Recovery modules.
"""

import pytest
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.database import Database
from src.core.backup_manager import BackupManager
from src.core.recovery_engine import RecoveryEngine


@pytest.fixture
def backup_system():
    """Create database and backup manager for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        db_path = tmpdir / "test.db"
        backup_dir = tmpdir / "backups"
        
        db = Database(db_path)
        backup_mgr = BackupManager(db, backup_dir, max_backups=5)
        recovery = RecoveryEngine(db, backup_mgr)
        
        yield db, backup_mgr, recovery
        db.close_connection()


class TestBackupManager:
    def test_create_backup(self, backup_system):
        """Test backup creation."""
        db, backup_mgr, recovery = backup_system
        
        backup_info = backup_mgr.create_backup("test")
        
        assert backup_info is not None
        assert backup_info.filepath.exists()
        assert backup_info.size_bytes > 0
        assert backup_info.is_valid is True

    def test_list_backups(self, backup_system):
        """Test listing backups."""
        db, backup_mgr, recovery = backup_system
        
        backup_mgr.create_backup("test1")
        backup_mgr.create_backup("test2")
        
        backups = backup_mgr.list_backups()
        assert len(backups) >= 2

    def test_backup_rotation(self, backup_system):
        """Test backup rotation."""
        db, backup_mgr, recovery = backup_system
        backup_mgr.max_backups = 3
        
        for i in range(5):
            backup_mgr.create_backup(f"test{i}")
        
        backups = backup_mgr.list_backups()
        assert len(backups) <= 3

    def test_backup_verification(self, backup_system):
        """Test backup verification."""
        db, backup_mgr, recovery = backup_system
        
        backup_info = backup_mgr.create_backup("verify_test")
        is_valid, message = backup_mgr.verify_backup(backup_info.filename)
        
        assert is_valid is True


class TestRecoveryEngine:
    def test_recovery_stats(self, backup_system):
        """Test recovery stats."""
        db, backup_mgr, recovery = backup_system
        
        stats = recovery.get_recovery_stats()
        assert "total_recoveries" in stats
        assert "can_attempt_recovery" in stats

    def test_rebuild_indexes(self, backup_system):
        """Test index rebuild."""
        db, backup_mgr, recovery = backup_system
        
        result = recovery.rebuild_indexes()
        assert result.success is True
