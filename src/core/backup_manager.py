"""
Self-Healing Database - Backup Manager Module
Automatic scheduled backups with rotation and verification.
"""

import shutil
import hashlib
import sqlite3
import logging
import threading
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class BackupInfo:
    """Information about a backup."""
    filename: str
    filepath: Path
    timestamp: datetime
    size_bytes: int
    checksum: str
    is_valid: bool


class BackupManager:
    """
    Database backup management with:
    - Automatic scheduled backups
    - Backup rotation (keep last N backups)
    - Backup integrity verification
    - Point-in-time recovery support
    """

    def __init__(
        self,
        database,
        backup_dir: Path,
        max_backups: int = 10,
        verify_after_backup: bool = True
    ):
        self.database = database
        self.backup_dir = Path(backup_dir)
        self.max_backups = max_backups
        self.verify_after_backup = verify_after_backup
        
        self._lock = threading.Lock()
        self._last_backup_time: Optional[datetime] = None
        self._backup_count = 0
        
        # Ensure backup directory exists
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Backup manager initialized. Backup dir: {self.backup_dir}")

    def create_backup(self, label: Optional[str] = None) -> Optional[BackupInfo]:
        """
        Create a backup of the database.
        
        Args:
            label: Optional label for the backup
            
        Returns:
            BackupInfo if successful, None otherwise
        """
        with self._lock:
            try:
                timestamp = datetime.now()
                label_str = f"_{label}" if label else ""
                filename = f"backup_{timestamp.strftime('%Y%m%d_%H%M%S')}{label_str}.db"
                backup_path = self.backup_dir / filename
                
                # Use SQLite's backup API for consistency
                source_path = self.database.db_path
                
                # Create backup using SQLite backup API
                with sqlite3.connect(str(source_path)) as source_conn:
                    with sqlite3.connect(str(backup_path)) as backup_conn:
                        source_conn.backup(backup_conn)
                
                # Calculate checksum
                checksum = self._calculate_checksum(backup_path)
                
                # Get size
                size_bytes = backup_path.stat().st_size
                
                # Verify if requested
                is_valid = True
                if self.verify_after_backup:
                    is_valid = self._verify_backup(backup_path)
                
                backup_info = BackupInfo(
                    filename=filename,
                    filepath=backup_path,
                    timestamp=timestamp,
                    size_bytes=size_bytes,
                    checksum=checksum,
                    is_valid=is_valid
                )
                
                self._last_backup_time = timestamp
                self._backup_count += 1
                
                # Log the backup action
                self.database.log_healing_action(
                    action_type="BACKUP",
                    description=f"Created backup: {filename}",
                    status="SUCCESS" if is_valid else "UNVERIFIED",
                    details=f"Size: {size_bytes} bytes, Checksum: {checksum}"
                )
                
                logger.info(f"Backup created: {filename} ({size_bytes} bytes)")
                
                # Rotate old backups
                self._rotate_backups()
                
                return backup_info
                
            except Exception as e:
                logger.error(f"Backup failed: {e}")
                self.database.log_healing_action(
                    action_type="BACKUP",
                    description="Backup creation failed",
                    status="FAILED",
                    details=str(e)
                )
                return None

    def _calculate_checksum(self, filepath: Path) -> str:
        """Calculate MD5 checksum of a file."""
        hash_md5 = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def _verify_backup(self, backup_path: Path) -> bool:
        """Verify backup integrity by running integrity check."""
        try:
            with sqlite3.connect(str(backup_path)) as conn:
                cursor = conn.cursor()
                cursor.execute("PRAGMA integrity_check")
                result = cursor.fetchone()
                return result[0] == 'ok'
        except Exception as e:
            logger.error(f"Backup verification failed: {e}")
            return False

    def _rotate_backups(self) -> None:
        """Remove old backups keeping only max_backups."""
        backups = self.list_backups()
        
        if len(backups) > self.max_backups:
            # Sort by timestamp (oldest first)
            backups.sort(key=lambda b: b.timestamp)
            
            # Remove oldest backups
            to_remove = backups[:-self.max_backups]
            for backup in to_remove:
                try:
                    backup.filepath.unlink()
                    logger.info(f"Removed old backup: {backup.filename}")
                except Exception as e:
                    logger.error(f"Failed to remove backup {backup.filename}: {e}")

    def list_backups(self) -> List[BackupInfo]:
        """List all available backups."""
        backups = []
        
        for filepath in self.backup_dir.glob("backup_*.db"):
            try:
                stat = filepath.stat()
                
                # Parse timestamp from filename
                parts = filepath.stem.split('_')
                if len(parts) >= 3:
                    date_str = parts[1]
                    time_str = parts[2]
                    timestamp = datetime.strptime(
                        f"{date_str}_{time_str}",
                        "%Y%m%d_%H%M%S"
                    )
                else:
                    timestamp = datetime.fromtimestamp(stat.st_mtime)
                
                backups.append(BackupInfo(
                    filename=filepath.name,
                    filepath=filepath,
                    timestamp=timestamp,
                    size_bytes=stat.st_size,
                    checksum="",  # Don't calculate for listing
                    is_valid=True  # Assume valid for listing
                ))
            except Exception as e:
                logger.warning(f"Could not parse backup {filepath}: {e}")
        
        # Sort by timestamp (newest first)
        backups.sort(key=lambda b: b.timestamp, reverse=True)
        return backups

    def get_latest_backup(self) -> Optional[BackupInfo]:
        """Get the most recent backup."""
        backups = self.list_backups()
        return backups[0] if backups else None

    def verify_backup(self, backup_filename: str) -> Tuple[bool, str]:
        """
        Verify a specific backup file.
        
        Returns:
            Tuple of (is_valid, message)
        """
        backup_path = self.backup_dir / backup_filename
        
        if not backup_path.exists():
            return False, f"Backup not found: {backup_filename}"
        
        is_valid = self._verify_backup(backup_path)
        message = "Backup is valid" if is_valid else "Backup integrity check failed"
        
        return is_valid, message

    def get_backup_stats(self) -> Dict[str, Any]:
        """Get backup statistics."""
        backups = self.list_backups()
        total_size = sum(b.size_bytes for b in backups)
        
        return {
            "backup_count": len(backups),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "oldest_backup": backups[-1].timestamp.isoformat() if backups else None,
            "newest_backup": backups[0].timestamp.isoformat() if backups else None,
            "last_backup_time": self._last_backup_time.isoformat() if self._last_backup_time else None,
            "backups_created": self._backup_count,
            "max_backups": self.max_backups,
            "backup_dir": str(self.backup_dir)
        }

    def delete_backup(self, backup_filename: str) -> bool:
        """Delete a specific backup."""
        backup_path = self.backup_dir / backup_filename
        
        try:
            if backup_path.exists():
                backup_path.unlink()
                logger.info(f"Deleted backup: {backup_filename}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete backup {backup_filename}: {e}")
            return False

    def cleanup_invalid_backups(self) -> int:
        """Remove all invalid backups."""
        removed = 0
        for backup in self.list_backups():
            is_valid = self._verify_backup(backup.filepath)
            if not is_valid:
                if self.delete_backup(backup.filename):
                    removed += 1
        return removed
