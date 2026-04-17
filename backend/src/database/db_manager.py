import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Optional
import threading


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
