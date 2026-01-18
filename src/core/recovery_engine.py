"""
Self-Healing Database - Recovery Engine Module
Automatic recovery from corruption and failures.
"""

import shutil
import sqlite3
import logging
import threading
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class RecoveryType(Enum):
    RESTORE_BACKUP = "restore_backup"
    REPAIR_DATABASE = "repair_database"
    REBUILD_INDEXES = "rebuild_indexes"
    RESET_CONNECTION = "reset_connection"


@dataclass
class RecoveryResult:
    success: bool
    recovery_type: RecoveryType
    message: str
    details: Optional[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class RecoveryEngine:
    def __init__(self, database, backup_manager, max_recovery_attempts: int = 3, cooldown_seconds: int = 60):
        self.database = database
        self.backup_manager = backup_manager
        self.max_recovery_attempts = max_recovery_attempts
        self.cooldown_seconds = cooldown_seconds
        self._lock = threading.Lock()
        self._recovery_attempts = 0
        self._last_recovery_time: Optional[datetime] = None
        self._recovery_history: List[RecoveryResult] = []
        logger.info("Recovery engine initialized")

    def can_attempt_recovery(self) -> Tuple[bool, str]:
        with self._lock:
            if self._recovery_attempts >= self.max_recovery_attempts:
                return False, f"Max recovery attempts ({self.max_recovery_attempts}) reached"
            if self._last_recovery_time:
                elapsed = (datetime.now() - self._last_recovery_time).total_seconds()
                if elapsed < self.cooldown_seconds:
                    return False, f"Cooldown active, {self.cooldown_seconds - elapsed:.0f}s remaining"
            return True, "Ready for recovery"

    def attempt_recovery(self, issue_type: str = "unknown") -> RecoveryResult:
        can_recover, reason = self.can_attempt_recovery()
        if not can_recover:
            return RecoveryResult(False, RecoveryType.RESET_CONNECTION, reason)
        
        with self._lock:
            self._recovery_attempts += 1
            self._last_recovery_time = datetime.now()
        
        logger.info(f"Attempting recovery for: {issue_type}")
        
        strategies = [
            (self._try_reset_connection, RecoveryType.RESET_CONNECTION),
            (self._try_repair_database, RecoveryType.REPAIR_DATABASE),
            (self._try_restore_backup, RecoveryType.RESTORE_BACKUP),
        ]
        
        for strategy_func, recovery_type in strategies:
            try:
                success, message = strategy_func()
                if success:
                    result = RecoveryResult(True, recovery_type, message)
                    self._log_recovery(result)
                    with self._lock:
                        self._recovery_attempts = 0
                    return result
            except Exception as e:
                logger.error(f"Strategy {recovery_type.value} failed: {e}")
        
        result = RecoveryResult(False, RecoveryType.RESTORE_BACKUP, "All recovery strategies failed")
        self._log_recovery(result)
        return result

    def _try_reset_connection(self) -> Tuple[bool, str]:
        logger.info("Trying connection reset...")
        if self.database.reset_connection():
            result = self.database.execute("SELECT 1")
            if result.success:
                return True, "Connection reset successful"
        return False, "Connection reset failed"

    def _try_repair_database(self) -> Tuple[bool, str]:
        logger.info("Trying database repair...")
        result = self.database.execute("VACUUM")
        if result.success:
            is_valid, _ = self.database.check_integrity()
            if is_valid:
                return True, "Database repaired with VACUUM"
        result = self.database.execute("REINDEX")
        if result.success:
            is_valid, _ = self.database.check_integrity()
            if is_valid:
                return True, "Database repaired with REINDEX"
        return False, "Repair strategies unsuccessful"

    def _try_restore_backup(self) -> Tuple[bool, str]:
        logger.info("Trying backup restoration...")
        return self.restore_from_latest_backup()

    def restore_from_latest_backup(self) -> Tuple[bool, str]:
        latest_backup = self.backup_manager.get_latest_backup()
        if not latest_backup:
            return False, "No backups available"
        return self.restore_from_backup(latest_backup.filename)

    def restore_from_backup(self, backup_filename: str) -> Tuple[bool, str]:
        backup_path = self.backup_manager.backup_dir / backup_filename
        if not backup_path.exists():
            return False, f"Backup not found: {backup_filename}"
        
        if not self.backup_manager._verify_backup(backup_path):
            return False, f"Backup {backup_filename} failed integrity check"
        
        try:
            self.database.close_connection()
            db_path = Path(self.database.db_path)
            corrupted_path = db_path.with_suffix('.db.corrupted')
            if db_path.exists():
                shutil.copy2(db_path, corrupted_path)
            shutil.copy2(backup_path, db_path)
            
            result = self.database.execute("SELECT 1")
            if result.success:
                is_valid, _ = self.database.check_integrity()
                if is_valid:
                    if corrupted_path.exists():
                        corrupted_path.unlink()
                    self.database.log_healing_action("RESTORE", f"Restored from: {backup_filename}", "SUCCESS")
                    return True, f"Successfully restored from {backup_filename}"
            
            if corrupted_path.exists():
                shutil.copy2(corrupted_path, db_path)
            return False, "Restored database failed verification"
        except Exception as e:
            return False, f"Restoration error: {str(e)}"

    def _log_recovery(self, result: RecoveryResult) -> None:
        self._recovery_history.append(result)
        self.database.log_healing_action("RECOVERY", f"{result.recovery_type.value}: {result.message}", 
                                         "SUCCESS" if result.success else "FAILED", result.details)

    def rebuild_indexes(self) -> RecoveryResult:
        result = self.database.execute("REINDEX")
        success = result.success
        recovery_result = RecoveryResult(success, RecoveryType.REBUILD_INDEXES,
                                        "Indexes rebuilt" if success else f"Failed: {result.error}")
        self._log_recovery(recovery_result)
        return recovery_result

    def reset_recovery_counter(self) -> None:
        with self._lock:
            self._recovery_attempts = 0

    def get_recovery_stats(self) -> Dict[str, Any]:
        total = len(self._recovery_history)
        successful = sum(1 for r in self._recovery_history if r.success)
        return {
            "total_recoveries": total, "successful_recoveries": successful,
            "failed_recoveries": total - successful,
            "success_rate": (successful / total * 100) if total > 0 else 100,
            "current_attempts": self._recovery_attempts, "max_attempts": self.max_recovery_attempts,
            "cooldown_seconds": self.cooldown_seconds,
            "last_recovery_time": self._last_recovery_time.isoformat() if self._last_recovery_time else None,
            "can_attempt_recovery": self.can_attempt_recovery()[0]
        }

    def get_recovery_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        return [{"success": r.success, "type": r.recovery_type.value, "message": r.message,
                 "timestamp": r.timestamp.isoformat()} for r in self._recovery_history[-limit:]]
