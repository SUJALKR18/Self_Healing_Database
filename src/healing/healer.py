"""
Self-Healing Database - Healer Module
Main healing orchestrator.
"""

import logging
import threading
import time
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


class HealingAction(Enum):
    RESET_CONNECTION = "reset_connection"
    RESTORE_BACKUP = "restore_backup"
    RUN_VACUUM = "run_vacuum"
    RUN_ANALYZE = "run_analyze"
    REBUILD_INDEXES = "rebuild_indexes"
    CREATE_BACKUP = "create_backup"


@dataclass
class HealingEvent:
    action: HealingAction
    trigger: str
    success: bool
    message: str
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class Healer:
    def __init__(self, database, health_monitor, backup_manager, recovery_engine, optimizer,
                 enabled: bool = True, cooldown_seconds: int = 30, max_actions_per_hour: int = 10):
        self.database = database
        self.health_monitor = health_monitor
        self.backup_manager = backup_manager
        self.recovery_engine = recovery_engine
        self.optimizer = optimizer
        self.enabled = enabled
        self.cooldown_seconds = cooldown_seconds
        self.max_actions_per_hour = max_actions_per_hour
        
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_action_time: Optional[datetime] = None
        self._actions_this_hour: int = 0
        self._hour_start: datetime = datetime.now()
        self._healing_history: List[HealingEvent] = []
        self._alert_callbacks: List[Callable] = []
        
        logger.info("Healer initialized")

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._healing_loop, daemon=True)
        self._thread.start()
        logger.info("Healer started")

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Healer stopped")

    def _healing_loop(self) -> None:
        while self._running:
            if self.enabled:
                try:
                    self._check_and_heal()
                except Exception as e:
                    logger.error(f"Healing error: {e}")
            time.sleep(self.cooldown_seconds)

    def _check_and_heal(self) -> None:
        report = self.health_monitor.get_last_report()
        if not report:
            return
        
        from .diagnostics import IssueType
        from ..core.health_monitor import HealthStatus
        
        if report.status == HealthStatus.HEALTHY:
            return
        
        if not self._can_take_action():
            return
        
        failed_checks = [c for c in report.checks if not c.passed]
        for check in failed_checks:
            action = self._determine_action(check.check_name)
            if action:
                self._execute_healing(action, f"Health check failed: {check.check_name}")
                break

    def _can_take_action(self) -> bool:
        now = datetime.now()
        if (now - self._hour_start).total_seconds() > 3600:
            self._hour_start = now
            self._actions_this_hour = 0
        
        if self._actions_this_hour >= self.max_actions_per_hour:
            return False
        
        if self._last_action_time:
            if (now - self._last_action_time).total_seconds() < self.cooldown_seconds:
                return False
        return True

    def _determine_action(self, check_name: str) -> Optional[HealingAction]:
        actions_map = {
            "connection": HealingAction.RESET_CONNECTION,
            "integrity": HealingAction.RESTORE_BACKUP,
            "query_latency": HealingAction.RUN_ANALYZE,
            "disk_space": HealingAction.RUN_VACUUM,
            "error_rate": HealingAction.REBUILD_INDEXES
        }
        return actions_map.get(check_name)

    def _execute_healing(self, action: HealingAction, trigger: str) -> HealingEvent:
        logger.info(f"Executing healing: {action.value} (trigger: {trigger})")
        
        success, message = False, "Unknown action"
        
        if action == HealingAction.RESET_CONNECTION:
            success = self.database.reset_connection()
            message = "Connection reset" if success else "Connection reset failed"
        elif action == HealingAction.RESTORE_BACKUP:
            success, message = self.recovery_engine.restore_from_latest_backup()
        elif action == HealingAction.RUN_VACUUM:
            success = self.optimizer.run_vacuum()
            message = "VACUUM completed" if success else "VACUUM failed"
        elif action == HealingAction.RUN_ANALYZE:
            success = self.optimizer.run_analyze()
            message = "ANALYZE completed" if success else "ANALYZE failed"
        elif action == HealingAction.REBUILD_INDEXES:
            result = self.recovery_engine.rebuild_indexes()
            success, message = result.success, result.message
        elif action == HealingAction.CREATE_BACKUP:
            backup = self.backup_manager.create_backup("healing")
            success = backup is not None
            message = f"Backup created: {backup.filename}" if success else "Backup failed"
        
        event = HealingEvent(action, trigger, success, message)
        self._record_action(event)
        return event

    def _record_action(self, event: HealingEvent) -> None:
        with self._lock:
            self._healing_history.append(event)
            self._last_action_time = datetime.now()
            self._actions_this_hour += 1
        
        self.database.log_healing_action("HEALING", f"{event.action.value}: {event.message}",
                                        "SUCCESS" if event.success else "FAILED", event.trigger)
        
        for callback in self._alert_callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Alert callback error: {e}")

    def manual_heal(self, action: HealingAction) -> HealingEvent:
        return self._execute_healing(action, "Manual trigger")

    def add_alert_callback(self, callback: Callable) -> None:
        self._alert_callbacks.append(callback)

    def get_healing_stats(self) -> Dict[str, Any]:
        total = len(self._healing_history)
        successful = sum(1 for e in self._healing_history if e.success)
        return {
            "enabled": self.enabled, "is_running": self._running,
            "total_actions": total, "successful_actions": successful,
            "failed_actions": total - successful,
            "success_rate": (successful / total * 100) if total > 0 else 100,
            "actions_this_hour": self._actions_this_hour,
            "max_actions_per_hour": self.max_actions_per_hour,
            "cooldown_seconds": self.cooldown_seconds,
            "last_action_time": self._last_action_time.isoformat() if self._last_action_time else None
        }

    def get_healing_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        return [{
            "action": e.action.value, "trigger": e.trigger, "success": e.success,
            "message": e.message, "timestamp": e.timestamp.isoformat()
        } for e in self._healing_history[-limit:]]
