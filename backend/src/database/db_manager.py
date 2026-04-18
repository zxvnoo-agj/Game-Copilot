import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Optional


class DatabaseManager:
    """SQLite database connection manager with connection pooling"""

    _instance: Optional["DatabaseManager"] = None
    _lock = threading.Lock()

    def __init__(self, database_path: str = "data/game_copilot.db"):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._pool_size = 5
        self._connections: list[sqlite3.Connection] = []
        self._pool_lock = threading.Lock()
        self._initialized = False
        self._init_pool()

    def __new__(cls, database_path: str = "data/game_copilot.db") -> "DatabaseManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def _init_pool(self) -> None:
        """Initialize connection pool"""
        if self._initialized:
            return

        with self._pool_lock:
            if self._initialized:
                return

            for _ in range(self._pool_size):
                conn = sqlite3.connect(
                    str(self.database_path), check_same_thread=False, timeout=30.0
                )
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("PRAGMA journal_mode = WAL")
                self._connections.append(conn)

            self._initialized = True

    @contextmanager
    def get_connection(self):
        """Get a connection from the pool"""
        if not self._initialized:
            self._init_pool()

        with self._pool_lock:
            if not self._connections:
                raise RuntimeError("No available connections in pool")
            conn = self._connections.pop(0)
        try:
            yield conn
        finally:
            with self._pool_lock:
                self._connections.append(conn)

    def initialize(self) -> None:
        """Initialize database schema"""
        from .schema import create_tables

        with self.get_connection() as conn:
            create_tables(conn)

    def execute_many(
        self, sql: str, parameters: list[tuple]
    ) -> int:
        """Execute many statements in a single transaction.

        Args:
            sql: SQL statement with placeholders
            parameters: List of parameter tuples

        Returns:
            Number of rows affected
        """
        with self.get_connection() as conn:
            conn.executemany(sql, parameters)
            conn.commit()
            return conn.total_changes

    def execute_transaction(
        self, operations: list[tuple[str, tuple]]
    ) -> None:
        """Execute multiple SQL operations in a transaction.

        Args:
            operations: List of (sql, params) tuples
        """
        with self.get_connection() as conn:
            try:
                for sql, params in operations:
                    conn.execute(sql, params)
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def check_health(self) -> dict[str, any]:
        """Check database health and return statistics."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = [row[0] for row in cursor.fetchall()]

            stats = {
                "tables": tables,
                "connection_pool_size": len(self._connections),
                "database_path": str(self.database_path),
                "database_size_bytes": self.database_path.stat().st_size
                if self.database_path.exists()
                else 0,
            }

            # Memory-specific stats
            if "memory_chunks" in tables:
                cursor = conn.execute("SELECT COUNT(*) FROM memory_chunks")
                stats["memory_chunk_count"] = cursor.fetchone()[0]

                cursor = conn.execute(
                    "SELECT COUNT(*) FROM memory_chunks WHERE embedding IS NOT NULL"
                )
                stats["memory_vector_count"] = cursor.fetchone()[0]

            if "memory_sessions" in tables:
                cursor = conn.execute("SELECT COUNT(*) FROM memory_sessions")
                stats["memory_session_count"] = cursor.fetchone()[0]

            return stats

    def close_all(self) -> None:
        """Close all connections in the pool"""
        with self._pool_lock:
            for conn in self._connections:
                conn.close()
            self._connections.clear()
            self._initialized = False


def get_db_manager() -> DatabaseManager:
    """Get the singleton database manager instance"""
    return DatabaseManager()
