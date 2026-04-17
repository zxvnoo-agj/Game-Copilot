import json
import logging
from datetime import datetime
from typing import Any, Optional

import numpy as np

from database.db_manager import get_db_manager
from models.memory_chunk import MemoryChunk
from models.memory_session import MemorySession

logger = logging.getLogger(__name__)

# Try to import sqlite-vec for accelerated vector search
try:
    import sqlite_vec

    SQLITE_VEC_AVAILABLE = True
    logger.info("sqlite-vec available for accelerated vector search")
except ImportError:
    SQLITE_VEC_AVAILABLE = False
    logger.info("sqlite-vec not available, using Python fallback for vector search")


class MemoryRepository:
    """SQLite repository for memory operations"""

    def __init__(self):
        self.db_manager = get_db_manager()

    def create_session(self, session: MemorySession) -> None:
        """Create a new memory session"""
        with self.db_manager.get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO memory_sessions (session_id, created_at, expires_at, context_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    session.session_id,
                    int(session.created_at.timestamp()),
                    int(session.expires_at.timestamp()),
                    session.context_json,
                ),
            )
            conn.commit()

    def create_chunk(self, chunk: MemoryChunk) -> int:
        """Create a memory chunk and return its ID"""
        embedding_blob = None
        if chunk.embedding is not None:
            embedding_blob = chunk.embedding

        with self.db_manager.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO memory_chunks (chunk_text, source_type, source_id, session_id, created_at, metadata_json, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk.chunk_text,
                    chunk.source_type,
                    chunk.source_id,
                    chunk.session_id,
                    int(chunk.created_at.timestamp()),
                    json.dumps(chunk.metadata) if chunk.metadata else None,
                    embedding_blob,
                ),
            )
            conn.commit()
            return cursor.lastrowid

    def search_fts5(self, query: str, top_k: int = 10) -> list[tuple[int, str, float]]:
        """Search using FTS5 full-text index.

        Returns:
            List of (id, chunk_text, rank) tuples
        """
        with self.db_manager.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT rowid, chunk_text, rank
                FROM memory_fts
                WHERE chunk_text MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (query, top_k),
            )
            return [(row[0], row[1], row[2]) for row in cursor.fetchall()]

    def search_vector_sqlite_vec(
        self, query_embedding: np.ndarray, top_k: int = 10
    ) -> list[tuple[int, str, float]]:
        """Search using sqlite-vec extension (primary method).

        Returns:
            List of (id, chunk_text, distance) tuples
        """
        if not SQLITE_VEC_AVAILABLE:
            raise RuntimeError("sqlite-vec not available")

        with self.db_manager.get_connection() as conn:
            # Enable vec extension
            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)

            cursor = conn.execute(
                """
                SELECT id, chunk_text, vec_distance_L2(embedding, vec_f32(?)) as distance
                FROM memory_chunks
                WHERE embedding IS NOT NULL
                ORDER BY distance
                LIMIT ?
                """,
                (query_embedding.tobytes(), top_k),
            )
            return [(row[0], row[1], row[2]) for row in cursor.fetchall()]

    def search_vector_python(
        self, query_embedding: np.ndarray, top_k: int = 10
    ) -> list[tuple[int, str, float]]:
        """Search using Python cosine similarity (fallback when sqlite-vec unavailable).

        Returns:
            List of (id, chunk_text, distance) tuples
        """
        with self.db_manager.get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, chunk_text, embedding FROM memory_chunks WHERE embedding IS NOT NULL"
            )
            rows = cursor.fetchall()

        if not rows:
            return []

        results = []
        query_norm = np.linalg.norm(query_embedding)

        for row_id, chunk_text, embedding_blob in rows:
            vector = np.frombuffer(embedding_blob, dtype=np.float32)
            similarity = np.dot(query_embedding, vector) / (
                query_norm * np.linalg.norm(vector)
            )
            # Convert similarity to distance (1 - similarity)
            distance = 1.0 - similarity
            results.append((row_id, chunk_text, distance))

        # Sort by distance (ascending)
        results.sort(key=lambda x: x[2])
        return results[:top_k]

    def get_chunks_by_session(self, session_id: str) -> list[MemoryChunk]:
        """Get all chunks for a session"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, chunk_text, source_type, source_id, session_id, created_at, metadata_json, embedding
                FROM memory_chunks
                WHERE session_id = ?
                ORDER BY created_at DESC
                """,
                (session_id,),
            )
            return [self._row_to_chunk(row) for row in cursor.fetchall()]

    def get_chunk_by_id(self, chunk_id: int) -> MemoryChunk | None:
        """Get a chunk by ID"""
        with self.db_manager.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, chunk_text, source_type, source_id, session_id, created_at, metadata_json, embedding
                FROM memory_chunks
                WHERE id = ?
                """,
                (chunk_id,),
            )
            row = cursor.fetchone()
            if row:
                return self._row_to_chunk(row)
            return None

    def delete_expired_sessions(self, before_timestamp: int) -> int:
        """Delete expired sessions and their chunks. Returns count deleted."""
        with self.db_manager.get_connection() as conn:
            # Get expired session IDs
            cursor = conn.execute(
                "SELECT session_id FROM memory_sessions WHERE expires_at < ?",
                (before_timestamp,),
            )
            session_ids = [row[0] for row in cursor.fetchall()]

            if not session_ids:
                return 0

            # Delete chunks for expired sessions
            placeholders = ",".join("?" * len(session_ids))
            conn.execute(
                f"DELETE FROM memory_chunks WHERE session_id IN ({placeholders})",
                session_ids,
            )

            # Delete sessions
            conn.execute(
                f"DELETE FROM memory_sessions WHERE session_id IN ({placeholders})",
                session_ids,
            )

            conn.commit()
            return len(session_ids)

    def get_stats(self) -> dict[str, Any]:
        """Get memory statistics"""
        with self.db_manager.get_connection() as conn:
            chunk_count = conn.execute(
                "SELECT COUNT(*) FROM memory_chunks"
            ).fetchone()[0]
            session_count = conn.execute(
                "SELECT COUNT(*) FROM memory_sessions"
            ).fetchone()[0]
            vector_count = conn.execute(
                "SELECT COUNT(*) FROM memory_chunks WHERE embedding IS NOT NULL"
            ).fetchone()[0]

        return {
            "chunk_count": chunk_count,
            "session_count": session_count,
            "vector_count": vector_count,
        }

    def _row_to_chunk(self, row: tuple) -> MemoryChunk:
        """Convert database row to MemoryChunk"""
        return MemoryChunk(
            id=row[0],
            chunk_text=row[1],
            source_type=row[2],
            source_id=row[3],
            session_id=row[4],
            created_at=datetime.fromtimestamp(row[5]),
            metadata=json.loads(row[6]) if row[6] else None,
            embedding=row[7],
        )


# Singleton instance
_memory_repository: MemoryRepository | None = None


def get_memory_repository() -> MemoryRepository:
    """Get or create memory repository singleton"""
    global _memory_repository
    if _memory_repository is None:
        _memory_repository = MemoryRepository()
    return _memory_repository
