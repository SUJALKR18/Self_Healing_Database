"""
Self-Healing Database - Configuration Module
Centralized configuration for all components.
"""

import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = DATA_DIR / "backups"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
BACKUP_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Database configuration
DATABASE_CONFIG = {
    "path": DATA_DIR / "database.db",
    "timeout": 30,
    "check_same_thread": False,
    "isolation_level": "DEFERRED",
}

# Health monitor configuration
HEALTH_CONFIG = {
    "check_interval_seconds": 10,
    "connection_timeout": 5,
    "max_query_latency_ms": 1000,
    "disk_usage_warning_percent": 80,
    "disk_usage_critical_percent": 95,
}

# Backup configuration
BACKUP_CONFIG = {
    "backup_dir": BACKUP_DIR,
    "backup_interval_minutes": 30,
    "max_backups": 10,
    "verify_after_backup": True,
}

# Recovery configuration
RECOVERY_CONFIG = {
    "auto_recover": True,
    "max_recovery_attempts": 3,
    "recovery_cooldown_seconds": 60,
}

# Optimizer configuration
OPTIMIZER_CONFIG = {
    "vacuum_interval_hours": 6,
    "analyze_interval_hours": 2,
    "auto_index_threshold": 100,  # Suggest index after N similar queries
}

# Healer configuration
HEALER_CONFIG = {
    "enabled": True,
    "max_healing_actions_per_hour": 10,
    "cooldown_between_heals_seconds": 30,
}

# Dashboard configuration
DASHBOARD_CONFIG = {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": False,
}

# Logging configuration
LOGGING_CONFIG = {
    "log_file": LOGS_DIR / "self_healing_db.log",
    "max_log_size_mb": 10,
    "backup_count": 5,
    "log_level": "INFO",
}
