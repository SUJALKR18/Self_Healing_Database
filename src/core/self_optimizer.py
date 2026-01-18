"""
Self-Healing Database - Self Optimizer Module
Automatic optimization of database performance.
"""

import logging
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict

logger = logging.getLogger(__name__)


class SelfOptimizer:
    def __init__(self, database, vacuum_interval_hours: int = 6, analyze_interval_hours: int = 2):
        self.database = database
        self.vacuum_interval = timedelta(hours=vacuum_interval_hours)
        self.analyze_interval = timedelta(hours=analyze_interval_hours)
        self._lock = threading.Lock()
        self._last_vacuum: Optional[datetime] = None
        self._last_analyze: Optional[datetime] = None
        self._query_patterns: Dict[str, int] = defaultdict(int)
        self._optimization_history: List[Dict] = []
        logger.info("Self optimizer initialized")

    def run_vacuum(self) -> bool:
        logger.info("Running VACUUM...")
        result = self.database.execute("VACUUM")
        if result.success:
            self._last_vacuum = datetime.now()
            self._log_optimization("VACUUM", "Database vacuumed", True)
            logger.info(f"VACUUM completed in {result.execution_time_ms:.2f}ms")
        return result.success

    def run_analyze(self) -> bool:
        logger.info("Running ANALYZE...")
        result = self.database.execute("ANALYZE")
        if result.success:
            self._last_analyze = datetime.now()
            self._log_optimization("ANALYZE", "Statistics updated", True)
            logger.info(f"ANALYZE completed in {result.execution_time_ms:.2f}ms")
        return result.success

    def check_and_optimize(self) -> Dict[str, Any]:
        actions = []
        now = datetime.now()
        
        if self._last_vacuum is None or (now - self._last_vacuum) > self.vacuum_interval:
            if self.run_vacuum():
                actions.append("VACUUM")
        
        if self._last_analyze is None or (now - self._last_analyze) > self.analyze_interval:
            if self.run_analyze():
                actions.append("ANALYZE")
        
        return {"actions_taken": actions, "timestamp": now.isoformat()}

    def get_table_stats(self) -> List[Dict[str, Any]]:
        result = self.database.execute("""
            SELECT name, 
                   (SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND tbl_name=m.name) as index_count
            FROM sqlite_master m 
            WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_%'
        """)
        if not result.success:
            return []
        
        stats = []
        for row in result.data or []:
            count_result = self.database.execute(f"SELECT COUNT(*) as cnt FROM {row['name']}")
            row_count = count_result.data[0]['cnt'] if count_result.success else 0
            stats.append({"table": row['name'], "row_count": row_count, "index_count": row['index_count']})
        return stats

    def get_index_suggestions(self) -> List[Dict[str, str]]:
        suggestions = []
        for table in self.get_table_stats():
            if table['row_count'] > 1000 and table['index_count'] == 0:
                suggestions.append({
                    "table": table['table'],
                    "suggestion": f"Consider adding an index on frequently queried columns in '{table['table']}'"
                })
        return suggestions

    def _log_optimization(self, action: str, description: str, success: bool) -> None:
        self._optimization_history.append({
            "action": action, "description": description, "success": success,
            "timestamp": datetime.now().isoformat()
        })
        self.database.log_healing_action("OPTIMIZATION", description, "SUCCESS" if success else "FAILED")

    def get_optimization_stats(self) -> Dict[str, Any]:
        return {
            "last_vacuum": self._last_vacuum.isoformat() if self._last_vacuum else None,
            "last_analyze": self._last_analyze.isoformat() if self._last_analyze else None,
            "vacuum_interval_hours": self.vacuum_interval.total_seconds() / 3600,
            "analyze_interval_hours": self.analyze_interval.total_seconds() / 3600,
            "total_optimizations": len(self._optimization_history),
            "table_stats": self.get_table_stats(),
            "index_suggestions": self.get_index_suggestions()
        }

    def get_optimization_history(self, limit: int = 20) -> List[Dict]:
        return self._optimization_history[-limit:]
