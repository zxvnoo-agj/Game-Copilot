import logging
from datetime import datetime, timedelta
from typing import Any

from database.memory_repository import MemoryRepository, get_memory_repository
from models.memory_chunk import MemoryChunk
from models.memory_search_result import MemorySearchResult
from models.memory_session import MemorySession
from utils.chunker import chunk_text

logger = logging.getLogger(__name__)

# RRF constant
RRF_K = 60
# Relevance threshold for auto-retrieval
RELEVANCE_THRESHOLD = 0.6


class MemoryService:
    """Core service for managing memory storage and retrieval"""

    def __init__(
        self,
        repository: MemoryRepository | None = None,
        embedding_service=None,
    ):
        self.repository = repository or get_memory_repository()
        self.embedding_service = embedding_service

    async def store_memory(
        self,
        text: str,
        session_id: str,
        source_type: str = "session_raw",
        metadata: dict[str, Any] | None = None,
    ) -> list[MemoryChunk]:
        """Store text as memory chunks.

        Args:
            text: Text content to store
            session_id: Session identifier
            source_type: Type of memory content
            metadata: Optional metadata

        Returns:
            List of stored MemoryChunk objects
        """
        # Split into chunks
        chunks_text = chunk_text(text)
        if not chunks_text:
            return []

        stored_chunks = []

        for chunk_text_content in chunks_text:
            chunk = MemoryChunk(
                chunk_text=chunk_text_content,
                source_type=source_type,
                source_id=session_id,
                session_id=session_id,
                metadata=metadata,
            )

            # Generate embedding if service available
            if self.embedding_service and self.embedding_service.is_available():
                try:
                    embedding = await self.embedding_service.encode_text(
                        chunk_text_content
                    )
                    chunk.embedding = embedding.tobytes()
                except Exception as e:
                    logger.warning(f"Failed to generate embedding: {e}")

            # Store in database
            chunk_id = self.repository.create_chunk(chunk)
            chunk.id = chunk_id
            stored_chunks.append(chunk)

        logger.info(f"Stored {len(stored_chunks)} chunks for session {session_id}")
        return stored_chunks

    async def search_memories(
        self,
        query: str,
        top_k: int = 5,
        session_id: str | None = None,
        min_relevance: float = RELEVANCE_THRESHOLD,
    ) -> list[MemorySearchResult]:
        """Search memories using hybrid approach (FTS5 + vector).

        Args:
            query: Search query
            top_k: Number of results to return
            session_id: Optional session filter
            min_relevance: Minimum relevance score

        Returns:
            List of MemorySearchResult sorted by relevance
        """
        # Step 1: FTS5 keyword search
        keyword_results = self.repository.search_fts5(query, top_k=top_k * 2)

        # Step 2: Vector similarity search (if embedding service available)
        vector_results = []
        if self.embedding_service and self.embedding_service.is_available():
            try:
                query_embedding = await self.embedding_service.encode_text(query)
                # Try sqlite-vec first, fallback to Python
                try:
                    vector_results = self.repository.search_vector_sqlite_vec(
                        query_embedding, top_k=top_k * 2
                    )
                    logger.debug("Using sqlite-vec for vector search")
                except Exception:
                    vector_results = self.repository.search_vector_python(
                        query_embedding, top_k=top_k * 2
                    )
                    logger.debug("Using Python fallback for vector search")
            except Exception as e:
                logger.warning(f"Vector search failed, using keywords only: {e}")

        # Step 3: RRF fusion
        if vector_results:
            # Hybrid search: use RRF to combine keyword and vector results
            fused_scores = self._rrf_fusion(keyword_results, vector_results, k=RRF_K)

            # Step 4: Build results
            results = []
            for chunk_id, score in fused_scores[:top_k]:
                if score < min_relevance:
                    continue

                chunk = self.repository.get_chunk_by_id(chunk_id)
                if chunk:
                    if session_id and chunk.session_id != session_id:
                        continue

                    # Find ranks
                    keyword_rank = next(
                        (i + 1 for i, (id_, _, _) in enumerate(keyword_results) if id_ == chunk_id),
                        None,
                    )
                    vector_distance = next(
                        (dist for id_, _, dist in vector_results if id_ == chunk_id),
                        None,
                    )

                    results.append(
                        MemorySearchResult(
                            chunk=chunk,
                            relevance_score=score,
                            keyword_rank=keyword_rank,
                            vector_distance=vector_distance,
                        )
                    )

            return results
        else:
            # Fallback to FTS5-only search when vector search unavailable
            # Use normalized BM25 scores instead of RRF
            results = []
            for rank, (chunk_id, _chunk_text, bm25_score) in enumerate(keyword_results[:top_k], start=1):
                chunk = self.repository.get_chunk_by_id(chunk_id)
                if chunk:
                    if session_id and chunk.session_id != session_id:
                        continue

                    # For FTS5-only, use a more lenient threshold
                    # BM25 score is negative (lower = better match)
                    # Consider it a match if it's in the top FTS5 results
                    # and the absolute score is below a reasonable threshold
                    if abs(bm25_score) > 10.0:  # Very poor match
                        continue

                    # Normalize BM25 score to 0-1 range (lower abs = higher relevance)
                    normalized_score = 1.0 / (1.0 + abs(bm25_score))

                    results.append(
                        MemorySearchResult(
                            chunk=chunk,
                            relevance_score=normalized_score,
                            keyword_rank=rank,
                            vector_distance=None,
                        )
                    )

            return results

    async def get_session_memories(
        self, session_id: str, include_expired: bool = False
    ) -> list[MemoryChunk]:
        """Get all memories for a session"""
        return self.repository.get_chunks_by_session(session_id)

    def create_session(self, session_id: str, ttl_hours: int = 24) -> MemorySession:
        """Create a new memory session"""
        now = datetime.now()
        session = MemorySession(
            session_id=session_id,
            created_at=now,
            expires_at=now + timedelta(hours=ttl_hours),
        )
        self.repository.create_session(session)
        return session

    async def cleanup_expired_memories(self, max_age_days: int = 7) -> dict[str, int]:
        """Clean up expired memories"""
        cutoff = int((datetime.now() - timedelta(days=max_age_days)).timestamp())
        deleted = self.repository.delete_expired_sessions(cutoff)
        return {"deleted_sessions": deleted}

    async def cleanup_old_chunks(self, max_age_days: int = 90) -> dict[str, int]:
        """Clean up memory chunks older than specified days (T049).

        This removes very old raw session chunks while keeping
        summary chunks and extracted events.

        Args:
            max_age_days: Maximum age in days before deletion

        Returns:
            Deletion statistics
        """
        cutoff = int((datetime.now() - timedelta(days=max_age_days)).timestamp())

        try:
            with self.repository.db_manager.get_connection() as conn:
                # Delete old session_raw chunks, keep event_extracted and summary
                cursor = conn.execute(
                    """
                    DELETE FROM memory_chunks
                    WHERE created_at < ?
                    AND source_type = 'session_raw'
                    """,
                    (cutoff,),
                )
                deleted_chunks = cursor.rowcount

                # Also clean up orphaned sessions
                cursor = conn.execute(
                    """
                    DELETE FROM memory_sessions
                    WHERE expires_at < ?
                    """,
                    (cutoff,),
                )
                deleted_sessions = cursor.rowcount

                conn.commit()

                if deleted_chunks > 0 or deleted_sessions > 0:
                    logger.info(
                        f"Cleaned up {deleted_chunks} old chunks and {deleted_sessions} expired sessions"
                    )

                return {
                    "deleted_chunks": deleted_chunks,
                    "deleted_sessions": deleted_sessions,
                }
        except Exception as e:
            logger.error(f"Failed to cleanup old chunks: {e}")
            return {"deleted_chunks": 0, "deleted_sessions": 0}

    async def search_long_term_memories(
        self, query: str, top_k: int = 3
    ) -> list[MemorySearchResult]:
        """Search long-term memories including summaries (T048).

        Searches both regular chunks and summary chunks for old memories.

        Args:
            query: Search query
            top_k: Number of results to return

        Returns:
            List of memory search results
        """
        # Search all memory types including summaries
        keyword_results = self.repository.search_fts5(query, top_k=top_k * 2)

        # Filter to only include summary and event_extracted for long-term
        long_term_results = []
        for chunk_id, _chunk_text, rank in keyword_results:
            chunk = self.repository.get_chunk_by_id(chunk_id)
            if chunk and chunk.source_type in ("summary", "event_extracted"):
                long_term_results.append(
                    MemorySearchResult(
                        chunk=chunk,
                        relevance_score=1.0 / (1.0 + abs(rank)),
                        keyword_rank=None,
                        vector_distance=None,
                    )
                )

        return long_term_results[:top_k]

    def get_stats(self) -> dict[str, Any]:
        """Get memory statistics"""
        return self.repository.get_stats()

    async def handle_empty_memory(self, query: str) -> str:
        """Handle case when no memories are found.

        Returns a natural response instead of showing confusion.

        Args:
            query: The user's query

        Returns:
            Empty string (no memory context to inject)
        """
        stats = self.get_stats()
        if stats.get("chunk_count", 0) == 0:
            logger.info("Memory library is empty, skipping retrieval")
        return ""

    def resolve_memory_conflicts(
        self, memories: list[MemorySearchResult]
    ) -> list[MemorySearchResult]:
        """Resolve conflicting memories by prioritizing recent ones.

        Args:
            memories: List of memory search results

        Returns:
            Filtered list with conflicts resolved
        """
        if not memories:
            return memories

        # Sort by created_at descending (most recent first)
        sorted_memories = sorted(
            memories,
            key=lambda x: x.chunk.created_at if x.chunk.created_at else datetime.min,
            reverse=True,
        )

        # Keep only the most recent version of similar memories
        seen_topics: set[str] = set()
        filtered: list[MemorySearchResult] = []

        for memory in sorted_memories:
            # Extract key topics from chunk text (simple approach)
            text = memory.chunk.chunk_text.lower()

            # Check for preference conflicts
            is_preference = any(
                kw in text for kw in ["喜欢", "讨厌", "prefer", "hate", "love"]
            )

            if is_preference:
                # For preferences, keep the most recent one only
                topic = self._extract_topic(text)
                if topic and topic not in seen_topics:
                    seen_topics.add(topic)
                    filtered.append(memory)
            else:
                filtered.append(memory)

        return filtered

    def _extract_topic(self, text: str) -> str | None:
        """Extract main topic from text for conflict detection."""
        # Simple topic extraction - can be improved with NLP
        words = text.split()
        if len(words) >= 2:
            return " ".join(words[:2])
        return text[:20] if text else None

    def _rrf_fusion(
        self,
        keyword_results: list[tuple[int, str, float]],
        vector_results: list[tuple[int, str, float]],
        k: int = 60,
    ) -> list[tuple[int, float]]:
        """Reciprocal Rank Fusion of keyword and vector results.

        Args:
            keyword_results: List of (id, text, rank) from FTS5
            vector_results: List of (id, text, distance) from vector search
            k: RRF constant (default 60)

        Returns:
            List of (id, fused_score) sorted by score descending
        """
        scores: dict[int, float] = {}

        # Add keyword scores (BM25 rank)
        for rank, (doc_id, _, _) in enumerate(keyword_results, start=1):
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (k + rank)

        # Add vector scores (distance-based rank)
        for rank, (doc_id, _, _) in enumerate(vector_results, start=1):
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (k + rank)

        # Sort by fused score descending
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)


# Singleton instance
_memory_service: MemoryService | None = None


def get_memory_service() -> MemoryService:
    """Get or create memory service singleton"""
    global _memory_service
    if _memory_service is None:
        from services.embedding_service import get_embedding_service

        _memory_service = MemoryService(embedding_service=get_embedding_service())
    return _memory_service
