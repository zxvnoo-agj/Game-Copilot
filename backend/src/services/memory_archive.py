import logging
from datetime import datetime, timedelta
from typing import Any

from database.memory_repository import get_memory_repository
from models.memory_chunk import MemoryChunk

logger = logging.getLogger(__name__)


class MemoryArchiveService:
    """Service for archiving old memories and managing long-term storage"""

    def __init__(self, repository=None):
        self.repository = repository or get_memory_repository()

    async def archive_old_memories(self, days: int = 7) -> dict[str, int]:
        """Archive memories older than specified days.

        Args:
            days: Archive memories older than this many days

        Returns:
            Statistics about archived memories
        """
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_timestamp = int(cutoff.timestamp())

        # Get old session IDs
        with self.repository.db_manager.get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT DISTINCT session_id
                FROM memory_chunks
                WHERE created_at < ? AND source_type = 'session_raw'
                """,
                (cutoff_timestamp,),
            )
            old_sessions = [row[0] for row in cursor.fetchall()]

        if not old_sessions:
            return {"archived_sessions": 0, "archived_chunks": 0}

        # Archive each session
        total_chunks = 0
        for session_id in old_sessions:
            chunks = self.repository.get_chunks_by_session(session_id)
            if chunks:
                # Create summary chunk
                await self._create_summary(session_id, chunks)
                total_chunks += len(chunks)

        # Delete old raw chunks (keep summaries)
        with self.repository.db_manager.get_connection() as conn:
            conn.execute(
                """
                DELETE FROM memory_chunks
                WHERE created_at < ? AND source_type = 'session_raw'
                """,
                (cutoff_timestamp,),
            )
            conn.commit()

        return {
            "archived_sessions": len(old_sessions),
            "archived_chunks": total_chunks,
        }

    async def _create_summary(self, session_id: str, chunks: list[MemoryChunk]) -> None:
        """Create a summary chunk from session chunks.

        Args:
            session_id: Session identifier
            chunks: List of chunks to summarize
        """
        if not chunks:
            return

        # Simple summary: concatenate key information
        texts = [c.chunk_text for c in chunks[:5]]  # Top 5 chunks
        summary_text = f"Session summary ({len(chunks)} exchanges): " + " | ".join(texts)

        # Truncate if too long
        if len(summary_text) > 500:
            summary_text = summary_text[:497] + "..."

        summary_chunk = MemoryChunk(
            chunk_text=summary_text,
            source_type="summary",
            source_id=session_id,
            session_id=session_id,
            metadata={"archived": True, "original_count": len(chunks)},
        )

        self.repository.create_chunk(summary_chunk)
        logger.info(f"Created summary for session {session_id} ({len(chunks)} chunks)")

    async def cleanup_expired(self, max_age_days: int = 90) -> dict[str, int]:
        """Clean up very old memories.

        Args:
            max_age_days: Delete memories older than this

        Returns:
            Statistics about cleaned up memories
        """
        cutoff = datetime.now() - timedelta(days=max_age_days)
        cutoff_timestamp = int(cutoff.timestamp())

        with self.repository.db_manager.get_connection() as conn:
            # Count before deletion
            cursor = conn.execute(
                "SELECT COUNT(*) FROM memory_chunks WHERE created_at < ?",
                (cutoff_timestamp,),
            )
            count = cursor.fetchone()[0]

            # Delete old chunks
            conn.execute(
                "DELETE FROM memory_chunks WHERE created_at < ?",
                (cutoff_timestamp,),
            )

            # Delete old sessions
            conn.execute(
                "DELETE FROM memory_sessions WHERE expires_at < ?",
                (cutoff_timestamp,),
            )

            conn.commit()

        return {"deleted_chunks": count}

    def get_memory_stats(self) -> dict[str, Any]:
        """Get comprehensive memory statistics"""
        stats = self.repository.get_stats()

        with self.repository.db_manager.get_connection() as conn:
            # Age distribution
            now = int(datetime.now().timestamp())
            day_ago = now - 86400
            week_ago = now - 604800
            month_ago = now - 2592000

            stats["chunks_last_24h"] = conn.execute(
                "SELECT COUNT(*) FROM memory_chunks WHERE created_at > ?",
                (day_ago,),
            ).fetchone()[0]

            stats["chunks_last_7d"] = conn.execute(
                "SELECT COUNT(*) FROM memory_chunks WHERE created_at > ?",
                (week_ago,),
            ).fetchone()[0]

            stats["chunks_last_30d"] = conn.execute(
                "SELECT COUNT(*) FROM memory_chunks WHERE created_at > ?",
                (month_ago,),
            ).fetchone()[0]

            # Source type distribution
            cursor = conn.execute(
                """
                SELECT source_type, COUNT(*)
                FROM memory_chunks
                GROUP BY source_type
                """
            )
            stats["by_source"] = dict(cursor.fetchall())

        return stats


# Singleton instance
_archive_service: MemoryArchiveService | None = None


def get_archive_service() -> MemoryArchiveService:
    """Get or create archive service singleton"""
    global _archive_service
    if _archive_service is None:
        _archive_service = MemoryArchiveService()
    return _archive_service
