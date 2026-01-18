"""
Self-Healing Database - Core Database Module
SQLite wrapper with connection pooling, retry logic, and transaction management.
"""

import sqlite3
import threading
import time
import logging
from pathlib import Path
from typing import Any, Optional, List, Dict, Tuple
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    """Result of a database query."""
    success: bool
    data: Optional[List[Dict[str, Any]]] = None
    rows_affected: int = 0
    error: Optional[str] = None
    execution_time_ms: float = 0.0


@dataclass
class DatabaseMetrics:
    """Metrics for database operations."""
    total_queries: int = 0
    successful_queries: int = 0
    failed_queries: int = 0
    total_execution_time_ms: float = 0.0
    last_query_time: Optional[datetime] = None
    connection_errors: int = 0
    retry_count: int = 0


class Database:
    """
    Self-healing SQLite database wrapper with:
    - Connection pooling
    - Automatic retry logic
    - Transaction management
    - Query execution with timeout protection
    - Metrics collection
    """

    def __init__(self, db_path: Path, timeout: int = 30, max_retries: int = 3):
        self.db_path = Path(db_path)
        self.timeout = timeout
        self.max_retries = max_retries
        self._local = threading.local()
        self._lock = threading.Lock()
        self.metrics = DatabaseMetrics()
        self._is_healthy = True
        
        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize the database
        self._init_database()
        
        logger.info(f"Database initialized at {self.db_path}")

    def _init_database(self) -> None:
        """Initialize the database with system tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create healing_log table to track all healing actions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS _healing_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    action_type TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL,
                    details TEXT
                )
            """)
            
            # Create metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS _metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    metadata TEXT
                )
            """)
            
            # Create sample data table for demonstration
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sample_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    value TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a thread-local database connection."""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            try:
                self._local.connection = sqlite3.connect(
                    str(self.db_path),
                    timeout=self.timeout,
                    check_same_thread=False,
                    isolation_level="DEFERRED"
                )
                self._local.connection.row_factory = sqlite3.Row
                # Enable foreign keys
                self._local.connection.execute("PRAGMA foreign_keys = ON")
                self._is_healthy = True
            except sqlite3.Error as e:
                self._is_healthy = False
                self.metrics.connection_errors += 1
                logger.error(f"Failed to connect to database: {e}")
                raise
        return self._local.connection

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = self._get_connection()
        try:
            yield conn
        except sqlite3.Error as e:
            conn.rollback()
            raise
        finally:
            pass  # Connection stays open for reuse

    def close_connection(self) -> None:
        """Close the thread-local connection."""
        if hasattr(self._local, 'connection') and self._local.connection:
            self._local.connection.close()
            self._local.connection = None

    def reset_connection(self) -> bool:
        """Reset the database connection (healing action)."""
        logger.info("Resetting database connection...")
        self.close_connection()
        try:
            self._get_connection()
            logger.info("Database connection reset successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to reset connection: {e}")
            return False

    def execute(
        self,
        query: str,
        params: Optional[Tuple] = None,
        retry: bool = True
    ) -> QueryResult:
        """
        Execute a SQL query with automatic retry logic.
        
        Args:
            query: SQL query to execute
            params: Query parameters
            retry: Whether to retry on failure
            
        Returns:
            QueryResult with success status and data
        """
        start_time = time.time()
        attempts = 0
        last_error = None
        
        while attempts < (self.max_retries if retry else 1):
            attempts += 1
            try:
                with self.get_connection() as conn:
                    cursor = conn.cursor()
                    
                    if params:
                        cursor.execute(query, params)
                    else:
                        cursor.execute(query)
                    
                    # Determine if this is a SELECT query
                    is_select = query.strip().upper().startswith("SELECT")
                    
                    if is_select:
                        rows = cursor.fetchall()
                        data = [dict(row) for row in rows]
                        rows_affected = len(data)
                    else:
                        conn.commit()
                        data = None
                        rows_affected = cursor.rowcount
                    
                    execution_time = (time.time() - start_time) * 1000
                    
                    # Update metrics
                    self.metrics.total_queries += 1
                    self.metrics.successful_queries += 1
                    self.metrics.total_execution_time_ms += execution_time
                    self.metrics.last_query_time = datetime.now()
                    
                    return QueryResult(
                        success=True,
                        data=data,
                        rows_affected=rows_affected,
                        execution_time_ms=execution_time
                    )
                    
            except sqlite3.Error as e:
                last_error = str(e)
                self.metrics.retry_count += 1
                logger.warning(f"Query failed (attempt {attempts}): {e}")
                
                if attempts < self.max_retries and retry:
                    # Try to reset connection before retry
                    self.reset_connection()
                    time.sleep(0.1 * attempts)  # Exponential backoff
        
        # All retries failed
        execution_time = (time.time() - start_time) * 1000
        self.metrics.total_queries += 1
        self.metrics.failed_queries += 1
        self.metrics.total_execution_time_ms += execution_time
        
        logger.error(f"Query failed after {attempts} attempts: {last_error}")
        
        return QueryResult(
            success=False,
            error=last_error,
            execution_time_ms=execution_time
        )

    def execute_many(
        self,
        query: str,
        params_list: List[Tuple]
    ) -> QueryResult:
        """Execute a query with multiple parameter sets."""
        start_time = time.time()
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.executemany(query, params_list)
                conn.commit()
                
                execution_time = (time.time() - start_time) * 1000
                self.metrics.total_queries += 1
                self.metrics.successful_queries += 1
                self.metrics.total_execution_time_ms += execution_time
                
                return QueryResult(
                    success=True,
                    rows_affected=cursor.rowcount,
                    execution_time_ms=execution_time
                )
                
        except sqlite3.Error as e:
            execution_time = (time.time() - start_time) * 1000
            self.metrics.total_queries += 1
            self.metrics.failed_queries += 1
            
            return QueryResult(
                success=False,
                error=str(e),
                execution_time_ms=execution_time
            )

    @contextmanager
    def transaction(self):
        """Context manager for explicit transactions."""
        with self.get_connection() as conn:
            try:
                yield conn
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise

    def check_integrity(self) -> Tuple[bool, str]:
        """
        Check database integrity using PRAGMA integrity_check.
        
        Returns:
            Tuple of (is_valid, message)
        """
        result = self.execute("PRAGMA integrity_check")
        
        if result.success and result.data:
            status = result.data[0].get('integrity_check', 'unknown')
            is_valid = status == 'ok'
            return is_valid, status
        
        return False, result.error or "Unknown error"

    def get_database_size(self) -> int:
        """Get the database file size in bytes."""
        if self.db_path.exists():
            return self.db_path.stat().st_size
        return 0

    def get_table_count(self) -> int:
        """Get the number of tables in the database."""
        result = self.execute(
            "SELECT COUNT(*) as count FROM sqlite_master WHERE type='table'"
        )
        if result.success and result.data:
            return result.data[0].get('count', 0)
        return 0

    def get_metrics(self) -> Dict[str, Any]:
        """Get current database metrics."""
        avg_query_time = 0
        if self.metrics.total_queries > 0:
            avg_query_time = (
                self.metrics.total_execution_time_ms / self.metrics.total_queries
            )
        
        return {
            "total_queries": self.metrics.total_queries,
            "successful_queries": self.metrics.successful_queries,
            "failed_queries": self.metrics.failed_queries,
            "success_rate": (
                self.metrics.successful_queries / self.metrics.total_queries * 100
                if self.metrics.total_queries > 0 else 100
            ),
            "avg_query_time_ms": round(avg_query_time, 2),
            "connection_errors": self.metrics.connection_errors,
            "retry_count": self.metrics.retry_count,
            "database_size_bytes": self.get_database_size(),
            "table_count": self.get_table_count(),
            "is_healthy": self._is_healthy,
        }

    def log_healing_action(
        self,
        action_type: str,
        description: str,
        status: str,
        details: Optional[str] = None
    ) -> None:
        """Log a healing action to the database."""
        self.execute(
            """
            INSERT INTO _healing_log (action_type, description, status, details)
            VALUES (?, ?, ?, ?)
            """,
            (action_type, description, status, details),
            retry=False
        )

    def get_healing_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent healing actions from the log."""
        result = self.execute(
            """
            SELECT * FROM _healing_log
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,)
        )
        return result.data if result.success else []

    def record_metric(
        self,
        metric_name: str,
        metric_value: float,
        metadata: Optional[str] = None
    ) -> None:
        """Record a metric to the database."""
        self.execute(
            """
            INSERT INTO _metrics (metric_name, metric_value, metadata)
            VALUES (?, ?, ?)
            """,
            (metric_name, metric_value, metadata),
            retry=False
        )

    # CRUD convenience methods for sample_data table
    
    def insert_sample(self, name: str, value: str) -> QueryResult:
        """Insert a sample record."""
        return self.execute(
            "INSERT INTO sample_data (name, value) VALUES (?, ?)",
            (name, value)
        )

    def get_samples(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get sample records."""
        result = self.execute(
            "SELECT * FROM sample_data ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        return result.data if result.success else []

    def update_sample(self, id: int, name: str, value: str) -> QueryResult:
        """Update a sample record."""
        return self.execute(
            """
            UPDATE sample_data 
            SET name = ?, value = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (name, value, id)
        )

    def delete_sample(self, id: int) -> QueryResult:
        """Delete a sample record."""
        return self.execute(
            "DELETE FROM sample_data WHERE id = ?",
            (id,)
        )
