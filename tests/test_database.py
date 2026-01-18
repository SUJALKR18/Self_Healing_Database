"""
Tests for the Database module.
"""

import pytest
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.database import Database


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        db = Database(db_path)
        yield db
        db.close_connection()


class TestDatabase:
    def test_database_initialization(self, temp_db):
        """Test database initializes correctly."""
        assert temp_db.db_path.exists()
        metrics = temp_db.get_metrics()
        assert metrics["is_healthy"] is True

    def test_execute_select(self, temp_db):
        """Test SELECT query execution."""
        result = temp_db.execute("SELECT 1 as test")
        assert result.success is True
        assert result.data[0]["test"] == 1

    def test_insert_and_select(self, temp_db):
        """Test INSERT and SELECT operations."""
        # Insert
        insert_result = temp_db.insert_sample("Test Name", "Test Value")
        assert insert_result.success is True
        
        # Select
        samples = temp_db.get_samples()
        assert len(samples) >= 1
        assert samples[0]["name"] == "Test Name"

    def test_integrity_check(self, temp_db):
        """Test database integrity check."""
        is_valid, message = temp_db.check_integrity()
        assert is_valid is True
        assert message == "ok"

    def test_metrics_collection(self, temp_db):
        """Test metrics are collected correctly."""
        # Execute some queries
        for i in range(5):
            temp_db.execute("SELECT 1")
        
        metrics = temp_db.get_metrics()
        assert metrics["total_queries"] >= 5
        assert metrics["successful_queries"] >= 5
        assert metrics["success_rate"] == 100

    def test_connection_reset(self, temp_db):
        """Test connection reset functionality."""
        success = temp_db.reset_connection()
        assert success is True
        
        # Verify connection works after reset
        result = temp_db.execute("SELECT 1")
        assert result.success is True

    def test_healing_log(self, temp_db):
        """Test healing action logging."""
        temp_db.log_healing_action("TEST", "Test action", "SUCCESS", "Details")
        history = temp_db.get_healing_history()
        assert len(history) >= 1
        assert history[0]["action_type"] == "TEST"
